"""End-to-end maintenance against the archived registry and offline provider fixtures."""
import offline_env  # noqa: F401
import contextlib
import copy
import io
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from test_probe_retry import RetryFixture
from test_resign import fixture_install_path
import aa_policy
import build_overlay
import probe_failure
import probe_sweep
import resign
import resign_checkpoint
import resign_plan
import transport_compat


class NarrowResignTests(RetryFixture, unittest.TestCase):
    source = "aa-v5.0.1-2026-11-19-v3"

    def setUp(self):
        # Isolate the historical five-row Mythos migration from later Claude
        # additions that would independently require ten fresh probes.
        historical = transport_compat.archive()[0]["snapshots"][self.source]["selectors"]
        scoped = {cid: spec for cid, spec in build_overlay.PROVEN.items()
                  if not cid.startswith("claude/") or cid in historical}
        scope = patch.object(build_overlay, "PROVEN", scoped)
        scope.start()
        self.addCleanup(scope.stop)
        super().setUp()
        self.all_rows = {row["config_id"] for row in probe_sweep.plan("claude")}
        self.mythos = {cid for cid in self.all_rows if "mythos" in cid}
        self.assertEqual((len(self.mythos), len(self.all_rows)), (5, 25))
        self.version = "1.0.0 (Claude Code)"
        self.smokes = []
        self.install_old_fixture()

    def install_old_fixture(self):
        rows = transport_compat.archive()[0]["snapshots"][self.source]["rows"]
        registry = dict(build_overlay.REGISTRY, snapshot={"id": self.source}, scored_configs=rows)
        with patch.object(build_overlay, "REGISTRY", registry), patch.object(
                build_overlay, "ROWS", {row["id"]: row for row in rows}):
            self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / "transport-contracts.local.json").read_bytes())

    def changed_contracts(self, field="candidate_model_ids"):
        # A second, synthetic archive changes an actual transport field. The
        # installed package and its current registry stay byte-for-byte intact.
        archive, pin = transport_compat.archive()
        archive = copy.deepcopy(archive)
        for row in archive["snapshots"][self.source]["rows"]:
            if row["id"] in self.mythos:
                if field == "candidate_model_ids":
                    row["transport_mapping"][field].append("retired-selector")
                else:
                    row[field] = "historical value"
        substitute = patch.object(transport_compat, "archive", return_value=(archive, pin))
        substitute.start()
        self.addCleanup(substitute.stop)
        self.install_old_fixture()

    def invoke(self, *flags, smoke_result=True, during_smoke=None):
        self.calls.clear()
        self.smokes.clear()
        self.preflights = []
        before = self.live.read_bytes()

        def probe(name, argv, *, root, vendor, **kwargs):
            if root.name == "session-preflight":
                entry = next(e for e in probe_sweep.plan(vendor) if e["name"] == name)
                self.preflights.append(entry["config_id"])
                return self.write_probe(root, entry, self.behavior.get(entry["config_id"], "pass"), vendor=vendor)
            return self.prober(name, argv, root=root, vendor=vendor, **kwargs)

        def smoke(vendor, overlay, path):
            self.assertNotEqual(path, self.live)
            if not self.carry_updates:  # A carry re-pins live before any probe.
                self.assertEqual(self.live.read_bytes(), before)
            self.smokes.append(vendor)
            if during_smoke:
                during_smoke()
            return smoke_result, "fixture smoke"
        command = ["--vendor", "claude", "--json", *flags]

        def run(args):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                code = resign.main(args)
            return code, json.loads(out.getvalue()), err.getvalue()

        with patch.object(probe_sweep.probe_module, "probe", probe), \
                patch.object(resign, "canary", side_effect=lambda cli: (True, self.version)), \
                patch.object(resign, "smoke", side_effect=smoke), \
                patch.object(resign.tool_carry, "reason",
                             resign.tool_carry.reason if self.carry_updates else lambda *a: None), \
                patch.object(sys.stdin, "isatty", return_value=False):
            check = "--check" in flags
            code, self.summary, self.log = run(command if check else [*command, "--check"])
            self.assertEqual((self.calls, self.preflights, self.smokes), ([], [], []))
            if not check:
                budget = self.summary["vendors"]["claude"]
                try:
                    code, self.summary, self.log = run(command)
                finally:
                    total = len(self.calls) + len(self.smokes) + len(self.preflights)
                    self.assertLessEqual(total, budget["max_real_requests"])
                if len(self.calls) == len(set(self.calls)):
                    # The published estimate includes the smoke on success. A
                    # rejected transaction can stop before that one request.
                    expected = budget["planned_real_requests"]
                    if code != resign.EXIT_OK and not self.smokes:
                        expected -= budget["planned_smoke_requests"]
                    self.assertEqual(total, expected)
        self.status = self.summary["vendors"]["claude"]
        return code

    def interrupt_batch(self):
        self.changed_contracts()
        before = self.live.read_bytes()
        self.failed = sorted(self.mythos)[-1]
        self.behavior[self.failed] = "timeout"
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR, self.log)
        self.assertEqual(self.live.read_bytes(), before)
        self.assertEqual(self.smokes, [])
        self.behavior.clear()

    def test_real_archived_five_and_score_note_only(self):
        before = self.live.read_bytes()
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT, self.log)
        self.assertEqual(self.status["changed_request_contracts"], [])
        self.assertCountEqual(self.status["locally_reverified_config_ids"], self.mythos)
        self.assertEqual(set(self.status["carried_config_ids"]), self.all_rows - self.mythos)
        self.assertEqual((self.status["planned_probe_requests"], self.status["planned_real_requests"]), (0, 1))
        self.assertEqual((self.calls, self.smokes, self.live.read_bytes()), ([], [], before))
        self.assertFalse((self.home / "resign-checkpoint-claude.json").exists())
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.smokes, ["claude"])
        self.assertIn("將對 claude 發 1 個真實請求", self.log)
        self.assertEqual(self.overlay()["snapshot_id"], build_overlay.REGISTRY["snapshot"]["id"])
        self.assertEqual(resign.verified(self.live)["claude"], 25)
        past = {m["config_id"]: m for m in json.loads(before)["mappings"]}
        for m in self.overlay()["mappings"]:
            if m["config_id"] not in self.all_rows:
                continue
            self.assertEqual(m["verified_at"], past[m["config_id"]]["verified_at"])
            self.assertEqual({k: v["sha256"] for k, v in m["evidence_refs"].items()},
                             {k: v["sha256"] for k, v in past[m["config_id"]]["evidence_refs"].items()})

    def test_actual_contract_change_probes_only_five_even_with_repeated_vendor(self):
        self.changed_contracts()
        self.assertEqual(self.invoke("--check", "--vendor", "claude"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["changed_request_contracts"], self.mythos)
        self.assertEqual((self.status["planned_probe_requests"], self.status["planned_real_requests"]), (5, 6))
        self.assertEqual(self.invoke("--vendor", "claude"), resign.EXIT_OK, self.log)
        self.assertCountEqual(self.calls, self.mythos)
        self.assertEqual(self.smokes, ["claude"])

    def test_new_contract_field_requires_fresh_evidence_even_if_argv_matches(self):
        self.changed_contracts("future_runner_mode")
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.mythos)
        self.assertEqual(self.status["locally_reverified_config_ids"], [])

    def test_expired_score_note_probes_only_the_expired_selector(self):
        cid = min(self.mythos)
        self.change_overlay(lambda o: next(m for m in o["mappings"] if m["config_id"] == cid)
                            .update(expires_at="2000-01-01T00:00:00Z"))
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT, self.log)
        self.assertEqual(self.status["probe_config_ids"], [cid])
        self.assertCountEqual(self.status["locally_reverified_config_ids"], self.mythos - {cid})
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual(self.calls, [cid])

    def test_changed_raw_response_cannot_be_rebound_to_the_new_score_note(self):
        cid = min(self.mythos)
        row = next(m for m in self.overlay()["mappings"] if m["config_id"] == cid)
        Path(row["evidence_refs"]["stdout"]["path"]).write_text("unrelated response")
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT, self.log)
        self.assertEqual(self.status["probe_config_ids"], [cid])
        self.assertCountEqual(self.status["locally_reverified_config_ids"], self.mythos - {cid})
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual(self.calls, [cid])

    def with_new_rows(self):
        missing = self.base / "uninstalled-selector-proofs"
        missing.mkdir()
        for cid in self.mythos:
            for path in (self.sweep_root / "evidence").glob(build_overlay.PROVEN[cid][2] + ".*"):
                path.rename(missing / path.name)
        self.install_old_fixture()

    def test_migration_containing_only_new_rows_still_requires_a_smoke(self):
        self.with_new_rows()
        original = self.live.read_bytes()
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT, self.log)
        self.assertCountEqual(self.status["probe_config_ids"], self.mythos)
        self.assertEqual(self.status["planned_real_requests"], 6)
        self.assertEqual(self.invoke("--no-smoke"), resign.EXIT_OPERATOR, self.log)
        self.assertEqual((self.calls, self.smokes, self.live.read_bytes()), ([], [], original))
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertCountEqual(self.calls, self.mythos)

    def assert_deterministic_install(self, failed):
        overlay = self.overlay()
        self.assertEqual(overlay["snapshot_id"], build_overlay.REGISTRY["snapshot"]["id"])
        self.assertEqual(resign.verified(self.live)["claude"], 24)
        ids = {m["config_id"] for m in overlay["mappings"] if m["identity"]["vendor"] == "claude"}
        self.assertEqual(ids, self.all_rows - {failed})
        self.assertIn(failed, self.summary["deterministic_failures"]["claude"])
        self.assertIn(failed, {u["config_id"] for u in overlay["unproven"]})

    def test_e1a_regressed_row_requires_consent_and_saves_positive_proofs(self):
        self.changed_contracts()
        failed = min(self.mythos)
        self.behavior[failed] = "wrong-model"
        original = self.live.read_bytes()
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR, self.log)
        self.assertEqual(self.live.read_bytes(), original)
        self.assertCountEqual(self.calls, self.mythos)
        self.assertFalse(self.smokes)
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["resumed_config_ids"], self.mythos - {failed})
        self.assertEqual(self.status["probe_config_ids"], [failed])
        self.assertEqual(self.status["planned_real_requests"], 2)
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR, self.log)
        self.assertEqual((self.calls, self.smokes), ([failed], []))
        self.assertEqual(self.live.read_bytes(), original)

    def test_e1b_explicit_shrink_after_hold_rechecks_only_the_failed_row(self):
        self.changed_contracts()
        failed = min(self.mythos)
        self.behavior[failed] = "wrong-model"
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR, self.log)
        self.assertEqual(self.invoke("--allow-shrink"), resign.EXIT_OK, self.log)
        self.assertEqual((self.calls, self.smokes), ([failed], ["claude"]))
        self.assert_deterministic_install(failed)
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual((self.calls, self.smokes), ([], []))

    def test_e2a_new_wrong_model_is_outstanding_while_its_siblings_install(self):
        self.with_new_rows()
        failed = min(self.mythos)
        self.behavior[failed] = "wrong-model"
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertTrue(self.summary["installed"])
        self.assertCountEqual(self.calls, self.mythos)
        self.assertEqual(self.smokes, ["claude"])
        self.assert_deterministic_install(failed)

    def test_e2b_followup_after_new_wrong_model_costs_zero(self):
        self.with_new_rows()
        failed = min(self.mythos)
        self.behavior[failed] = "wrong-model"
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        installed = self.live.read_bytes()
        self.assertEqual(self.invoke("--allow-shrink"), resign.EXIT_OK, self.log)
        self.assertEqual((self.calls, self.smokes), ([], []))
        self.assertFalse(self.summary["installed"])
        self.assertEqual(self.live.read_bytes(), installed)
        self.assert_deterministic_install(failed)

    def test_partial_batch_resumes_only_failed_row(self):
        self.interrupt_batch()
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertEqual(self.status["probe_config_ids"], [self.failed])
        self.assertEqual(self.status["planned_real_requests"], 2)
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual(self.calls, [self.failed])
        self.assertEqual(self.smokes, ["claude"])
        self.assertEqual(resign.verified(self.live)["claude"], 25)

    def test_recovery_with_an_answer_retry_stays_within_the_preview_limit(self):
        self.interrupt_batch()
        self.behavior[self.failed] = "missing-token"

        def recover(root, entry, record):
            self.behavior.pop(entry["config_id"], None)

        self.hook = recover
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertEqual((self.status["planned_real_requests"], self.status["max_real_requests"]), (2, 4))
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual((self.calls, self.smokes, self.preflights), ([self.failed, self.failed], ["claude"], []))

    def test_failed_smoke_reuses_all_rows_but_still_requires_smoke(self):
        self.changed_contracts()
        before = self.live.read_bytes()
        self.assertEqual(self.invoke(smoke_result=False), resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.live.read_bytes(), before)
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertEqual((self.status["planned_probe_requests"], self.status["planned_real_requests"]), (0, 1))
        self.assertEqual(self.invoke("--no-smoke"), resign.EXIT_OPERATOR)
        self.assertEqual(self.live.read_bytes(), before)
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual((self.calls, self.smokes), ([], ["claude"]))

    def test_expired_checkpoint_reprobes_required_rows(self):
        self.interrupt_batch()
        path = self.home / "resign-checkpoint-claude.json"
        checkpoint = json.loads(path.read_bytes())
        for row in checkpoint["rows"].values():
            row["saved_at"] = (datetime.now(timezone.utc) - probe_failure.COOLDOWN).isoformat()
        path.write_text(json.dumps(checkpoint))
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.mythos)

    def test_checkpoint_requires_private_file_mode(self):
        self.interrupt_batch()
        path = self.home / "resign-checkpoint-claude.json"
        data = json.loads(path.read_bytes())
        checkpoint = resign_checkpoint.Checkpoint(self.home, "claude", data["binding"])
        self.assertEqual(checkpoint._read(), data["rows"])
        path.chmod(0o644)
        self.assertEqual(checkpoint._read(), {})
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.mythos)

    def test_checkpoint_requires_binding_inside_each_descriptor(self):
        self.interrupt_batch()
        data = json.loads((self.home / "resign-checkpoint-claude.json").read_bytes())
        cid, row = next(iter(data["rows"].items()))
        entry = next(e for e in probe_sweep.plan("claude") if e["config_id"] == cid)
        root = self.home / "transport-evidence" / row["sweep"]
        now = datetime.now(timezone.utc)
        self.assertTrue(resign_checkpoint.proven_pass(root, entry, "claude", data["binding"], now, "selector-only"))
        self.assertFalse(resign_checkpoint.proven_pass(root, entry, "claude", "another-binding", now, "selector-only"))

    def test_annotation_rejects_hash_matched_evidence_with_negative_verdict(self):
        overlay = self.overlay()
        rows, source, _ = transport_compat.source_rows(overlay, build_overlay.REGISTRY)
        cid = min(self.mythos)
        mapping = next(m for m in overlay["mappings"] if m["config_id"] == cid)
        files = mapping["evidence_refs"]
        self.assertIn(cid, resign_plan.annotation_proofs(overlay, rows, source, {cid}, set()))
        stdout = Path(files["stdout"]["path"])
        stdout.write_text(json.dumps({"result": "unrelated response", "modelUsage": {"fixture-model": {}}}))
        files["stdout"]["sha256"] = aa_policy.evidence_digest(str(stdout))
        for ref in files.values():
            self.assertEqual(aa_policy.evidence_digest(ref["path"]), ref["sha256"])
        row = build_overlay.ROWS[cid]
        record = json.loads(Path(files["json"]["path"]).read_bytes())
        actual = transport_compat.checked_descriptor(row, transport_compat.selector_contract(row), files, record)
        self.assertEqual(actual["verdict"], "fail")
        self.assertEqual(actual["probed_at"], mapping["verified_at"])
        mapping["evidence_tier"] = actual["evidence_tier"]
        self.assertNotIn(cid, resign_plan.annotation_proofs(overlay, rows, source, {cid}, set()))

    def assert_annotation_refused(self, suffix, update):
        overlay = self.overlay()
        rows, source, _ = transport_compat.source_rows(overlay, build_overlay.REGISTRY)
        cid = min(self.mythos)
        mapping = next(m for m in overlay["mappings"] if m["config_id"] == cid)

        def accepted():
            return set(resign_plan.annotation_proofs(overlay, rows, source, self.mythos, set()))

        self.assertEqual(accepted(), self.mythos)
        ref = mapping["evidence_refs"][suffix]
        path = Path(ref["path"])
        data = json.loads(path.read_bytes())
        update(data)
        path.write_text(json.dumps(data))
        ref["sha256"] = aa_policy.evidence_digest(str(path))
        descriptor = json.loads(Path(mapping["evidence_refs"]["json"]["path"]).read_bytes())
        self.assertEqual(descriptor["verdict"], "pass")
        self.assertEqual(descriptor["evidence_tier"], mapping["evidence_tier"])
        self.assertEqual(descriptor["probed_at"], mapping["verified_at"])
        self.assertEqual(accepted(), self.mythos - {cid})

    def test_annotation_rejudges_the_model_in_the_raw_response(self):
        self.assert_annotation_refused("stdout", lambda out: out.update(modelUsage={"other-fixture-model": {}}))

    def test_annotation_rejudges_the_effort_in_the_recorded_command(self):
        def different_effort(record):
            command = record["command"]
            index = command.index("--effort") + 1
            command[index] = "low" if command[index] != "low" else "high"

        self.assert_annotation_refused("json", different_effort)

    def test_annotation_rejects_expired_descriptor(self):
        expired = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        self.assert_annotation_refused("json", lambda record: record.update(expires_at=expired))

    def test_changes_to_resign_or_policy_code_invalidate_checkpoint(self):
        self.interrupt_batch()
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertEqual(len(self.status["resumed_config_ids"]), 4)
        sha256 = build_overlay.sha256
        for name in ("resign.py", "resign_plan.py", "resign_checkpoint.py", "aa_policy.py"):
            changed = Path(resign_checkpoint.__file__).with_name(name)

            def changed_digest(path):
                return "0" * 64 if Path(path) == changed else sha256(path)

            with self.subTest(module=name), patch.object(build_overlay, "sha256", side_effect=changed_digest):
                self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
                self.assertEqual(self.status["resumed_config_ids"], [])
                self.assertCountEqual(self.status["probe_config_ids"], self.mythos)

    def test_another_target_snapshot_cannot_use_checkpoint(self):
        self.interrupt_batch()
        with patch.dict(build_overlay.REGISTRY["snapshot"], id="another-target"):
            self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertEqual(self.status["resumed_config_ids"], [])
        self.assertCountEqual(self.status["probe_config_ids"], self.mythos)

    def test_changed_cli_version_path_or_bytes_requires_full_sweep(self):
        self.interrupt_batch()
        self.version = "1.0.1 (Claude Code)"
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.all_rows)
        self.version = "1.0.0 (Claude Code)"
        self.bins["claude"].write_text("different executable")
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.all_rows)
        self.update("claude")
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.all_rows)

    def test_changed_signer_requires_origin_approval_even_at_same_path(self):
        self.interrupt_batch()
        self.signers["claude"] = "NEW0000001"
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertFalse(self.status["gate"]["allowed"])
        self.assertEqual(self.status["planned_real_requests"], 0)
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR)
        self.assertEqual((self.calls, self.smokes), ([], []))

    def test_current_snapshot_still_detects_version_or_signer_change(self):
        self.build(self.sweep_root)
        self.live.write_bytes((self.sweep_root / self.live.name).read_bytes())
        self.change_overlay(lambda o: resign_plan.source_pin(o, "claude", str(self.bins["claude"]))
                            .update(cli_version=self.version))
        self.assertEqual(self.invoke("--check"), resign.EXIT_OK)
        self.version = "2.0.0 (Claude Code)"
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["probe_config_ids"], self.all_rows)
        self.signers["claude"] = "NEW0000001"
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertFalse(self.status["gate"]["allowed"])
        self.assertEqual(self.status["planned_real_requests"], 0)

    def test_interrupted_process_retains_only_completed_proofs(self):
        self.changed_contracts()
        original = self.live.read_bytes()
        def fail_third(root, entry, record):
            if len(self.calls) == 3:
                raise OSError("fixture connection dropped")
        self.hook = fail_third
        with self.assertRaisesRegex(OSError, "fixture connection dropped"):
            self.invoke()
        passed = self.calls[:2]
        self.assertEqual(self.live.read_bytes(), original)
        self.hook = None
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["resumed_config_ids"], passed)
        self.assertEqual(self.status["planned_real_requests"], 4)
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertCountEqual(self.calls, self.mythos.difference(passed))

    def test_full_probe_on_cli_change_can_resume_environment_failure(self):
        original = self.live.read_bytes()
        self.update("claude")
        self.version = "2.0.0 (Claude Code)"
        cid = sorted(self.mythos)[-1]
        self.behavior[cid] = "quota"
        self.assertEqual(self.invoke(), resign.EXIT_OPERATOR, self.log)
        self.assertCountEqual(self.calls, self.all_rows)
        self.assertEqual(self.live.read_bytes(), original)
        self.behavior.clear()
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
        self.assertCountEqual(self.status["resumed_config_ids"], self.all_rows - {cid})
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual((self.calls, self.smokes), ([cid], ["claude"]))

    def test_default_carry_with_a_snapshot_move_probes_only_the_changed_contracts(self):
        # PR 230 narrowing still holds when a CLI update arrives with a snapshot
        # move: the update is carried at zero requests and only rows whose request
        # contract changed are probed, never the whole vendor.
        self.carry_updates = True
        self.changed_contracts()
        self.version = "2.0.0 (Claude Code)"
        self.update("claude")
        self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT, self.log)
        self.assertNotEqual(set(self.status["probe_config_ids"]), self.all_rows)
        self.assertLessEqual(set(self.status["probe_config_ids"]), self.mythos)
        self.assertIn("would re-pin", self.log)
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertLessEqual(set(self.calls), self.mythos)
        pins = [e["path"] for e in json.loads(self.live.read_text())["evidence"]
                if e.get("vendor") == "claude" and not e["path"].endswith(".sh")]
        self.assertEqual(pins, [str(self.bins["claude"])])

    def test_engine_or_runner_change_disables_reuse(self):
        self.interrupt_batch()
        engine = transport_compat.engine_contract()
        with patch.object(transport_compat, "engine_contract", return_value={**engine, "probe.py": "0" * 64}):
            self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
            self.assertCountEqual(self.status["probe_config_ids"], self.all_rows)
            self.assertEqual(self.status["resumed_config_ids"], [])
        anchors = resign.current_anchors()
        original = anchors["claude"]["runner"]
        moved = self.base / original.name
        moved.write_bytes(original.read_bytes())
        anchors["claude"]["runner"] = moved
        with patch.object(resign, "current_anchors", return_value=anchors):
            self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
            self.assertCountEqual(self.status["probe_config_ids"], self.all_rows)
            self.assertEqual(self.status["resumed_config_ids"], [])

    def test_non_aqua_preflight_counts_and_uses_a_fresh_selector(self):
        self.interrupt_batch()
        with patch.dict(os.environ), patch.object(sys, "platform", "darwin"), \
                patch.object(probe_sweep, "session_manager", return_value="Background"):
            os.environ.pop("OMNILANE_PROBE_ANY_SESSION")
            self.assertEqual(self.invoke("--check"), resign.EXIT_DRIFT)
            self.assertEqual(self.preflights, [])
            self.assertEqual((self.status["planned_preflight_requests"], self.status["planned_real_requests"],
                              self.status["max_real_requests"]), (1, 3, 5))
            self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
            self.assertEqual(self.preflights, [self.failed])
            proof = build_overlay.PROVEN[self.failed][2] + ".json"
            self.assertTrue((Path(self.summary["sweep_root"]) / "session-preflight" / "evidence" / proof).is_file())
            self.assertEqual((self.calls, self.smokes), ([self.failed], ["claude"]))

    def test_expiry_during_smoke_refuses_publication(self):
        self.interrupt_batch()
        before = self.live.read_bytes()
        def expire():
            path = self.home / "resign-checkpoint-claude.json"
            checkpoint = json.loads(path.read_bytes())
            for row in checkpoint["rows"].values():
                row["saved_at"] = "2000-01-01T00:00:00Z"
            path.write_text(json.dumps(checkpoint))
        self.assertEqual(self.invoke(during_smoke=expire), resign.EXIT_ROLLED_BACK, self.log)
        self.assertEqual(self.live.read_bytes(), before)

    def test_legacy_version_proof_requires_an_exact_known_layout(self):
        for vendor, output in (("claude", "2.1.3 (Claude Code)"), ("codex", "codex-cli 2.1.3"),
                               ("grok", "grok 2.1.3")):
            path = str(fixture_install_path(self.base, vendor, "2.1.3"))
            with self.subTest(vendor=vendor):
                self.assertTrue(resign_plan.version_matches({"path": path}, output))
                self.assertFalse(resign_plan.version_matches({"path": path}, output.replace("2.1.3", "2.1.30")))
        self.assertFalse(resign_plan.version_matches({"path": "/tmp/2.1.3"}, "2.1.3"))
        bundle = {"path": "/u/.local/share/claude/versions/bundles/"
                          "2.1.353@aa46899d581d.6ffdf3a6/claude.app/Contents/MacOS/claude"}
        self.assertTrue(resign_plan.version_matches(bundle, "2.1.353 (Claude Code)"))
        self.assertFalse(resign_plan.version_matches(bundle, "2.1.352 (Claude Code)"))

    def test_one_tampered_proof_is_reprobed(self):
        self.interrupt_batch()
        rows = json.loads((self.home / "resign-checkpoint-claude.json").read_bytes())["rows"]
        cid, row = next(iter(rows.items()))
        path = self.home / "transport-evidence" / row["sweep"] / "evidence" / (build_overlay.PROVEN[cid][2] + ".stdout")
        path.write_text("damaged proof")
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertCountEqual(self.calls, [cid, self.failed])

    def test_expiry_of_carried_proof_is_preserved(self):
        cid = min(self.all_rows - self.mythos)
        stamp = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        self.change_overlay(lambda o: next(m for m in o["mappings"] if m["config_id"] == cid).update(expires_at=stamp))
        self.assertEqual(self.invoke(), resign.EXIT_OK, self.log)
        self.assertEqual(next(m for m in self.overlay()["mappings"] if m["config_id"] == cid)["expires_at"], stamp)

    def test_concurrent_overlay_change_is_preserved(self):
        changed = self.live.read_bytes() + b"\n"
        self.assertEqual(self.invoke(during_smoke=lambda: self.live.write_bytes(changed)), resign.EXIT_ROLLED_BACK)
        self.assertEqual(self.live.read_bytes(), changed)


if __name__ == "__main__":
    unittest.main()
