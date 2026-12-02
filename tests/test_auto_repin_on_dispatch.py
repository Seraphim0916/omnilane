"""Offline tests for silent zero-request in-place re-pinning on dispatch."""
from __future__ import annotations

import offline_env  # noqa: F401
import home_isolation  # noqa: F401
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/lib"))
import aa_policy
import auto_repin
import build_overlay
import cli_provenance
import dispatch_confirmation
import origin_policy
import resign
import tool_carry
import transport_compat as compat


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_fake_cli(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


class AutoRepinOnDispatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.home = self.root / "omnilane-home"
        self.home.mkdir(parents=True, exist_ok=True)
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir(parents=True, exist_ok=True)
        self.cli_path = self.bin_dir / "codex"
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.0'; exit 0; fi\nexit 0\n")

        self.registry = json.loads((ROOT / "config/aa-model-policy.json").read_text(encoding="utf-8"))
        self.cid = "codex/gpt-6-1-sol-high"
        row = next(r for r in self.registry["scored_configs"] if r["id"] == self.cid)
        selector, model, name = build_overlay.PROVEN[self.cid]

        from probe_fixture import write_probe
        files = write_probe(self.root, "codex", dict(name=name, model=model, effort=row["effort"]))
        manifest = {"probe_runs": {self.cid: files}}
        self.manifest = self.root / "probe-manifest.json"
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")

        runner = ROOT / "scripts/runners/run-codex.sh"
        self.overlay = {
            "schema_version": 2,
            "snapshot_id": self.registry["snapshot"]["id"],
            "compatibility_version": compat.VERSION,
            "compatibility_sha256": compat.archive()[1],
            "host": socket.gethostname(),
            "evidence": [
                {"path": str(self.cli_path), "sha256": _sha(self.cli_path), "vendor": "codex",
                 "codesign": cli_provenance.facts(self.cli_path), "cli_version": "codex 1.0.0"},
                {"path": str(runner), "sha256": _sha(runner), "vendor": "codex"},
                {"path": str(self.manifest), "sha256": _sha(self.manifest)},
            ],
            "mappings": [{
                "config_id": self.cid,
                "identity": aa_policy._row_identity(row),
                "runtime_model": model,
                "runtime_effort": row["effort"],
                "selector_type": selector,
                "verification": "request-selector-contract",
                "source_snapshot_id": self.registry["snapshot"]["id"],
                "source_row_digest": compat.digest(compat.row_contract(row)),
                "evidence_refs": files,
                "verified_at": json.loads(Path(files["json"]["path"]).read_text())["probed_at"],
                "transport_contract_digest": compat.digest(dict(
                    version=compat.VERSION,
                    engine=compat.engine_contract(),
                    selector=compat.selector_contract(row),
                )),
            }],
        }
        self.overlay_path = self.root / "transport-contracts.local.json"
        self.overlay_path.write_text(json.dumps(self.overlay), encoding="utf-8")

        self.caller_ctx = self.root / "caller-context.json"
        caller_row = max(self.registry["scored_configs"], key=lambda r: r["score"])
        self.caller_ctx.write_text(json.dumps({
            "schema_version": 1,
            "snapshot_id": self.registry["snapshot"]["id"],
            "kind": "model",
            "caller": aa_policy._row_identity(caller_row),
            "inherited_ceiling": caller_row["score"],
        }), encoding="utf-8")

        env = dict(
            os.environ,
            OMNILANE_HOME=str(self.home),
            OMNILANE_AA_TRANSPORT_OVERLAY=str(self.overlay_path),
            PATH=f"{self.bin_dir}:{os.environ.get('PATH', '')}",
        )
        env.pop("OMNILANE_AA_OVERLAY_SHA256", None)
        env.pop("OMNILANE_AUTO_REPIN", None)
        self.env_patch = patch.dict(os.environ, env, clear=True)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)

    def _approved_origin_gate(self, vendor, recorded_signer, recorded_path, current_signer, current_path):
        return True, "origin-approved"

    def _rejected_origin_gate(self, vendor, recorded_signer, recorded_path, current_signer, current_path):
        return False, "signer-changed"

    def test_01_auto_repin_succeeds_under_approved_source_with_zero_requests(self):
        # Update CLI binary to simulate background upgrade
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.1'; exit 0; fi\nexit 0\n")
        # Before auto-repin: aa_policy refuses as stale
        reg_before = json.loads((ROOT / "config/aa-model-policy.json").read_text(encoding="utf-8"))
        aa_policy.apply_transport_overlay(reg_before)
        self.assertIn("codex", reg_before["_stale_transport_vendors"])

        messages = []
        with patch("origin_policy.gate", side_effect=self._approved_origin_gate), \
             patch("resign.cli_provenance.facts", return_value={"kind": "adhoc", "cdhash": "new-cdhash"}):
            ok = auto_repin.auto_repin_vendor("codex", self.overlay_path, log=messages.append)

        self.assertTrue(ok)
        self.assertEqual(len(messages), 1)
        self.assertIn("0 real requests", messages[0])
        # Verify backup created & overlay updated with carried state
        backups = list(self.root.glob("transport-contracts.local.json.before-carry-*"))
        self.assertEqual(len(backups), 1)
        updated = json.loads(self.overlay_path.read_text(encoding="utf-8"))
        self.assertIn("codex", updated[tool_carry.KEY])
        self.assertEqual(updated[tool_carry.KEY]["codex"]["reason"], "cli-changed")
        self.assertIn(self.cid, updated[tool_carry.KEY]["codex"]["config_ids"])

        # After auto-repin: aa_policy verifies codex cleanly
        reg_after = json.loads((ROOT / "config/aa-model-policy.json").read_text(encoding="utf-8"))
        aa_policy.apply_transport_overlay(reg_after)
        self.assertNotIn("codex", reg_after["_stale_transport_vendors"])

    def test_02_fails_closed_on_unapproved_signer_and_tampered_evidence(self):
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.1'; exit 0; fi\nexit 0\n")
        before_bytes = self.overlay_path.read_bytes()

        # Case A: signer changed / unapproved origin
        with patch("origin_policy.gate", side_effect=self._rejected_origin_gate), \
             patch("resign.cli_provenance.facts", return_value={"kind": "adhoc", "cdhash": "rogue"}):
            self.assertFalse(auto_repin.auto_repin_vendor("codex", self.overlay_path))
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

        # Case B: tampered raw evidence (manifest mismatch)
        self.manifest.write_text("{\"probe_runs\": {}}", encoding="utf-8")
        with patch("origin_policy.gate", side_effect=self._approved_origin_gate), \
             patch("resign.cli_provenance.facts", return_value={"kind": "adhoc", "cdhash": "new"}):
            self.assertFalse(auto_repin.auto_repin_vendor("codex", self.overlay_path))
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

    def test_03_disabled_via_env_or_sha_pin_leaves_overlay_untouched(self):
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.1'; exit 0; fi\nexit 0\n")
        before_bytes = self.overlay_path.read_bytes()

        with patch.dict(os.environ, {"OMNILANE_AUTO_REPIN": "0"}):
            self.assertFalse(auto_repin.auto_repin_vendor("codex", self.overlay_path))
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

        with patch.dict(os.environ, {"OMNILANE_AA_OVERLAY_SHA256": _sha(self.overlay_path)}):
            self.assertFalse(auto_repin.auto_repin_vendor("codex", self.overlay_path))
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

        # Verify dispatch.sh with OMNILANE_AUTO_REPIN=0 refuses stale vendor without touching overlay
        res = subprocess.run(
            ["bash", str(ROOT / "scripts/dispatch.sh"), "--caller-context", str(self.caller_ctx),
             "--transport-overlay", str(self.overlay_path),
             "--vendor", "codex", "--model", "gpt-6.1-sol", "--effort", "high",
             "bulk-mechanical", "ping"],
            env=dict(os.environ, OMNILANE_AUTO_REPIN="0"),
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("unknown-target-runtime", res.stderr, msg=res.stdout + res.stderr)
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

    def test_04_doctor_and_resign_check_remain_strictly_readonly(self):
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.1'; exit 0; fi\nexit 0\n")
        before_bytes = self.overlay_path.read_bytes()

        # doctor.sh --json
        subprocess.run(["bash", str(ROOT / "scripts/doctor.sh"), "--json"], capture_output=True, check=False)
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

        # resign.py --check
        subprocess.run([sys.executable, str(ROOT / "scripts/lib/resign.py"), "--check"],
                       capture_output=True, check=False)
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

        # dispatch.sh --dry-run
        subprocess.run(
            ["bash", str(ROOT / "scripts/dispatch.sh"), "--dry-run", "--operator-asserted-human",
             "--vendor", "codex", "--model", "gpt-6-1-sol", "--effort", "high",
             "bulk-mechanical", "ping"],
            capture_output=True, check=False,
        )
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

    def test_05_concurrent_resign_lock_fails_closed(self):
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.1'; exit 0; fi\nexit 0\n")
        before_bytes = self.overlay_path.read_bytes()
        with resign.resign_lock(self.overlay_path) as holder:
            self.assertIsNone(holder)
            # While lock is held, auto_repin must fail closed without touching live overlay
            with patch("origin_policy.gate", side_effect=self._approved_origin_gate):
                self.assertFalse(auto_repin.auto_repin_vendor("codex", self.overlay_path))
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

    def test_06_multi_row_single_tampered_probe_fails_closed(self):
        # Add a second verified row (codex/gpt-6-1-sol-medium) so overlay has 2 rows.
        cid2 = "codex/gpt-6-1-sol-medium"
        row2 = next(r for r in self.registry["scored_configs"] if r["id"] == cid2)
        sel2, model2, name2 = build_overlay.PROVEN[cid2]
        from probe_fixture import write_probe
        files2 = write_probe(self.root, "codex", dict(name=name2, model=model2, effort=row2["effort"]))
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["probe_runs"][cid2] = files2
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        # Update manifest sha256 in overlay evidence
        for ev in self.overlay["evidence"]:
            if "vendor" not in ev:
                ev["sha256"] = _sha(self.manifest)
        self.overlay["mappings"].append({
            "config_id": cid2,
            "identity": aa_policy._row_identity(row2),
            "runtime_model": model2,
            "runtime_effort": row2["effort"],
            "selector_type": sel2,
            "verification": "request-selector-contract",
            "source_snapshot_id": self.registry["snapshot"]["id"],
            "source_row_digest": compat.digest(compat.row_contract(row2)),
            "evidence_refs": files2,
            "verified_at": json.loads(Path(files2["json"]["path"]).read_text())["probed_at"],
            "transport_contract_digest": compat.digest(dict(
                version=compat.VERSION,
                engine=compat.engine_contract(),
                selector=compat.selector_contract(row2),
            )),
        })
        self.overlay_path.write_text(json.dumps(self.overlay), encoding="utf-8")

        # Tamper ONLY the 2nd row's raw probe JSON while updating CLI binary.
        Path(files2["json"]["path"]).write_text('{"tampered": true}', encoding="utf-8")
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.2'; exit 0; fi\nexit 0\n")
        before_bytes = self.overlay_path.read_bytes()

        with patch("origin_policy.gate", side_effect=self._approved_origin_gate), \
             patch("resign.cli_provenance.facts", return_value={"kind": "adhoc", "cdhash": "new-cdhash"}):
            ok = auto_repin.auto_repin_vendor("codex", self.overlay_path)

        self.assertFalse(ok)
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)

    @unittest.skipUnless(
        sys.platform == "darwin" and bool(shutil.which("codesign")) and bool(shutil.which("cc")),
        "requires macOS cc + codesign for Mach-O adhoc e2e",
    )
    def test_07_e2e_dispatch_sh_auto_repin_succeeds_under_approved_origin(self):
        # Use a real adhoc-signed Mach-O binary so origin_policy sees a valid signer kind ("adhoc")
        src_c = self.root / "fake_codex.c"
        src_c.write_text(
            '#include <stdio.h>\n#include <string.h>\n'
            'int main(int argc, char **argv) {\n'
            '  if (argc > 1 && strcmp(argv[1], "--version") == 0) { puts("codex 1.0.0"); return 0; }\n'
            '  puts("E2E_CODEX_OK"); return 0;\n'
            '}\n',
            encoding="utf-8",
        )
        subprocess.run(["cc", str(src_c), "-o", str(self.cli_path)], check=True)
        subprocess.run(["codesign", "--force", "--sign", "-", str(self.cli_path)],
                       capture_output=True, check=True)
        # Re-anchor initial overlay to this adhoc-signed binary
        self.overlay["evidence"][0]["sha256"] = _sha(self.cli_path)
        self.overlay["evidence"][0]["codesign"] = cli_provenance.facts(self.cli_path)
        self.overlay_path.write_text(json.dumps(self.overlay), encoding="utf-8")

        # Record real location trust in OMNILANE_HOME/transport-origins.local.json (0600)
        facts = cli_provenance.facts(self.cli_path)
        op_path = origin_policy.policy_path()
        op_path.write_text(json.dumps({
            "schema_version": 1,
            "host": socket.gethostname(),
            "vendors": {
                "codex": {
                    "channels": [{
                        "kind": "location",
                        "accepts": facts["kind"],
                        "install_family": origin_policy.install_family(self.cli_path),
                        "approved_at": "2026-12-02T00:00:00+00:00",
                        "approved_via": "operator",
                    }]
                }
            },
        }), encoding="utf-8")
        op_path.chmod(0o600)

        # Simulate background CLI upgrade (new binary bytes, same adhoc kind + approved location)
        src_c.write_text(
            '#include <stdio.h>\n#include <string.h>\n'
            'int main(int argc, char **argv) {\n'
            '  if (argc > 1 && strcmp(argv[1], "--version") == 0) { puts("codex 1.0.9"); return 0; }\n'
            '  puts("E2E_CODEX_OK"); return 0;\n'
            '}\n',
            encoding="utf-8",
        )
        subprocess.run(["cc", str(src_c), "-o", str(self.cli_path)], check=True)
        subprocess.run(["codesign", "--force", "--sign", "-", str(self.cli_path)],
                       capture_output=True, check=True)
        before_sha = _sha(self.overlay_path)

        res = subprocess.run(
            ["bash", str(ROOT / "scripts/dispatch.sh"), "--caller-context", str(self.caller_ctx),
             "--transport-overlay", str(self.overlay_path),
             "--vendor", "codex", "--model", "gpt-6.1-sol", "--effort", "high",
             "bulk-mechanical", "ping"],
            env=dict(os.environ),
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("auto re-pinned", res.stderr)
        self.assertIn("0 real requests", res.stderr)
        self.assertNotEqual(_sha(self.overlay_path), before_sha)
        updated = json.loads(self.overlay_path.read_text(encoding="utf-8"))
        self.assertIn("codex", updated[tool_carry.KEY])

    def test_08_no_auto_repin_flag_via_dispatch_sh(self):
        _write_fake_cli(self.cli_path, "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'codex 1.0.9'; exit 0; fi\nexit 0\n")
        before_bytes = self.overlay_path.read_bytes()

        res = subprocess.run(
            ["bash", str(ROOT / "scripts/dispatch.sh"), "--no-auto-repin",
             "--caller-context", str(self.caller_ctx),
             "--transport-overlay", str(self.overlay_path),
             "--vendor", "codex", "--model", "gpt-6.1-sol", "--effort", "high",
             "bulk-mechanical", "ping"],
            env=dict(os.environ),
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("unknown-target-runtime", res.stderr)
        self.assertEqual(self.overlay_path.read_bytes(), before_bytes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
