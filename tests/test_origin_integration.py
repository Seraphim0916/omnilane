"""Operator commands, source gate and transport proofs with fake vendor tools."""
import offline_env  # noqa: F401
import builtins
import copy
import hashlib
import io
import json
import os
import shlex
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import test_resign as fixture
import origin_policy as op
import resign
import verification_status as status

ROOT = Path(__file__).resolve().parents[1]

# Protected files: this branch must not change them. The gate is the pinned SHA-256 of each file's
# content at commit e662aba, so it runs in a shallow clone, a release archive, or with no git at all.
# A legitimate change to a protected file has to update this table in the same commit.
PROTECTED_BASE = "e662aba"
# Kimi's comment-only update adds the official URL; pin its new blob for git show.
PROTECTED_BLOBS = {
    "scripts/runners/run-kimi.sh": "8cc97136539dc2b92508386ff13f0e88bafe9121",
}
# AA snapshot proposals may update the listed engine, data, or pin artifacts;
# each old blob hash and every other protected runtime file remains a baseline.
SNAPSHOT_REBASE_BASE_SHA256 = {
    "scripts/lib/probe.py":
        "561c129266028c3549091ce36d28581b06833c87606b4d9a43b10ce6575cd719",
    "scripts/lib/transport_compat.py":
        "3534d96a4835a43b0265b8756c139922e3b542cd4ecbdffc9c7a484fc4e99512",
    "config/transport-compatibility.json":
        "3c5f261d348d011fe1eed40ef734cf188903b19d9915cf520a3487fa6292c63e",
    # The Gemini runner stopped silently truncating large tasks (G1).
    "scripts/runners/run-gemini.sh":
        "2e4c4c064f3228293ff63e882154be77bac256e6c40add3f25403f1e539ff12c",
    # Workers are told not to delegate; Codex also loses multi_agent and gets a
    # workdir temp dir; Claude thread parsing skips non-object events (C2-B06).
    "scripts/runners/run-claude.sh":
        "a84c59ec7adf04893b2833c503606717a3288ca290138e8176adc4bc42448945",
    "scripts/runners/run-codex.sh":
        "edf44622756a5c72358bbc6a105df191fa8c9d7899090a1590921da367fa721f",
    "scripts/runners/run-grok.sh":
        "120910ce341e9bbfebb33f64c7d6ac72e7578fcfe20642016a649f035f0b613b",
    # Bash 3.2 EXIT traps keep a set -u abort nonzero (TRAP32).
    "scripts/runners/run-openai-compat.sh":
        "e6e7b0cbf600823035f1714f0c617af14ddf530ecd4954744ad76ccea123e4f2",
    "scripts/runners/run-vote.sh":
        "22825848e8dfedd27b16029917cfbd4105a07b6f06e15ea1b0cb9c7d7d46c618",
}
PROTECTED_SHA256 = {
    "scripts/lib/probe.py":
        "908a9b437b421635ad4b3d38b94c6cab028a7b684970400623493a030e87f9c4",
    "scripts/lib/probe_sweep.py":
        "5b98a7facc460e94cfab573a88c4835df06b55f56f6f56d6576d0c5975d14bc7",
    "scripts/lib/transport_compat.py":
        "ff54d7101aea8d65eefe735ffee0c6f5e21a11854495a7e3796f492b010b55f8",
    "config/transport-compatibility.json":
        "2cf43f285cc075fdac8c145932934d807f0d6ff194ccb481220ffd6412f0f7f0",
    "scripts/runners/run-cerebras.sh":
        "7a981da6af5cc143d9801ffd5abef4b376cbd45f31a1ee09b40999839b007b1f",
    # Single-shot Claude keeps its JSON (modelUsage) for dispatch confirmation;
    # out.txt still holds only the answer text.
    "scripts/runners/run-claude.sh":
        "100c31b8dc7a43a1c5ec836ab0e3e7c486eb913dffdf404c03eed8deba4e230b",
    # Manual EOF continuation tracks the exact job marker in tool children.
    "scripts/runners/run-codex.sh":
        "41df8f843ca9f73aabc42e78b5d6d1b505d26203feb8410d7efe66caecf73107",
    "scripts/runners/run-deepseek.sh":
        "8aaf03eaeb3fc1c8d6a8ce7d2db2cf4dfb5a098b014a0cad73a91fb645b8b064",
    "scripts/runners/run-exec.sh":
        "bd44a523b02884d8d350197516fb1ef2d7e5ae98fbd726bd6d04def00d32ef9a",
    # Gemini records its private app root so dispatch can read the resolved model.
    "scripts/runners/run-gemini.sh":
        "946c46f2598b03413ba506ee1ad49b625951d5bf14a7d150ff47be4de891ff43",
    # Single-shot Grok keeps its json object (modelUsage) for dispatch
    # confirmation; out.txt still holds the text plain output prints. A
    # timed-out call is not retried.
    "scripts/runners/run-grok.sh":
        "e0dc9387d310d58be9a33e1dd28606db040bd8e1522dde098df094d03941a4d4",
    "scripts/runners/run-groq.sh":
        "29f741cdbe62535ed029e53ae9ee7cb8647fdb1a71179715e7e60ff21707237f",
    # Comment-only Kimi update with the official URL; runtime behavior is unchanged.
    "scripts/runners/run-kimi.sh":
        "10788ad27d80152003c1148a3082babc0f95edac2a5c11350c6429da10cb2b35",
    "scripts/runners/run-mistral.sh":
        "4893c2dc96ef193d6bd679638c81960ec911da82aea47dd0cee77bd459d8825a",
    "scripts/runners/run-openai-compat.sh":
        "ca3431c6527cd25bfe5d63d6fb47d910768826263689a3a4d29df16a5cbbde5e",
    "scripts/runners/run-opencode.sh":
        "7dd07be771fb8a60194cacd18b0eeeebd6535bd9a7d0a5e4bad314c87651c90d",
    "scripts/runners/run-openrouter.sh":
        "64ee12e583f143e5b2b23cb173d320ade83c4a3bdab91e19ea671642e2b170ab",
    "scripts/runners/run-qwen.sh":
        "aed846b06a287291c210b153f727153a537aae8bfc9b49894f431298db24183d",
    "scripts/runners/run-vote.sh":
        "b4f0f3bea5585dbdcdf555c9bd89e54937fbd2dc503720075d7cf896380b17bd",
    "scripts/runners/run-zai.sh":
        "45a05bf343ec4523d5f51ae1491ee444b26246576e8366c92a8f7238217833bc",
}


class IntegrationTests(unittest.TestCase):
    setUp = fixture.ResignTests.setUp
    vendor_of = fixture.ResignTests.vendor_of
    facts = fixture.ResignTests.facts
    descriptor = fixture.ResignTests.descriptor
    build = fixture.ResignTests.build
    update = fixture.ResignTests.update
    run_resign = fixture.ResignTests.run_resign
    pinned = fixture.ResignTests.pinned
    vendor_mappings = fixture.ResignTests.vendor_mappings

    def command(self, command, tty=True, answer=None, **kwargs):
        argv = shlex.split(command)
        self.assertEqual(argv[:2], ["omnilane", "resign"])
        with patch.object(sys.stdin, "isatty", return_value=tty), patch("builtins.input", return_value=answer or ""):
            try:
                return self.run_resign(_argv=argv[2:], **kwargs)
            except SystemExit as error:
                return error.code

    def permitted(self, vendor="claude"):
        registry, _ = resign.aa_policy.load_registry(ROOT / "config/aa-model-policy.json")
        return any(r["transport_mapping"].get("runtime_verified") for r in registry["scored_configs"] if r["vendor"] == vendor)

    def test_case08_nonterminal_trust_origin_is_refused(self):
        before = self.live.read_bytes()
        self.assertEqual(self.command("omnilane resign --trust-origin claude", tty=False), 20)
        self.assertFalse(op.policy_path().exists())
        self.assertEqual(self.live.read_bytes(), before)

    def test_case09_confirmation_is_required_and_has_no_bypass(self):
        for answer in ("", "yes", "TRUST claude wrong"):
            self.assertEqual(self.command("omnilane resign --trust-origin claude", answer=answer), 20)
            self.assertFalse(op.policy_path().exists())
        self.assertEqual(self.command("omnilane resign --trust-origin claude --yes"), 2)

    def test_case10_adhoc_requires_explicit_team_even_with_old_team(self):
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.command("omnilane resign --trust-origin claude", answer="TRUST claude TEST000000"), 20)
        self.assertFalse(op.policy_path().exists())
        self.assertEqual(self.command("omnilane resign --trust-origin claude --team TEST000001",
                                      answer="TRUST claude TEST000001"), 0)
        channel = op.load()["vendors"]["claude"]["channels"][0]
        self.assertEqual(channel["team_id"], "TEST000001")
        self.assertEqual(channel["identifier_family"], "")
        self.signers["claude"] = "TEST000001"
        self.update("claude")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)

    def trust_seen_before_prompt(self, command, answer):
        """What was already on screen when the operator was asked to type TRUST."""
        seen, prompts = [], []

        def ask(prompt):
            prompts.append(prompt)
            seen.extend(str(call.args[0]) for call in builtins.print.call_args_list if call.args)
            return answer
        with patch.object(sys.stdin, "isatty", return_value=True), patch("builtins.input", side_effect=ask):
            try:
                code = self.run_resign(_argv=shlex.split(command)[2:])
            except SystemExit as error:
                code = error.code
        self.assertEqual(len(prompts), 1)
        return code, seen, prompts[0]

    def doctor_output(self):
        import runpy
        output = io.StringIO()
        with patch.object(sys, "argv", ["overlay_health.py", str(ROOT)]), patch("sys.stdout", output):
            with self.assertRaises(SystemExit):
                runpy.run_path(str(ROOT / "scripts/lib/overlay_health.py"), run_name="__main__")
        return output.getvalue()

    def assert_team_wide_notice(self, text):
        for part in ("covers every program", "team TEST000001", "without --team", "verified factory sample",
                     "omnilane resign --trust-origin claude", "所有程式", "不加 --team"):
            self.assertIn(part, text)

    def test_a_team_wide_approval_says_so_before_asking_for_trust(self):
        self.signers["claude"] = "adhoc"
        command = "omnilane resign --trust-origin claude --team TEST000001"
        # The notice comes before the question, whatever the answer turns out to be.
        code, seen, prompt = self.trust_seen_before_prompt(command, "no")
        self.assertEqual(code, 20)
        self.assert_team_wide_notice("\n".join(seen))
        self.assertFalse(op.policy_path().exists())
        code, seen, prompt = self.trust_seen_before_prompt(command, "TRUST claude TEST000001")
        self.assertEqual(code, 0)
        self.assert_team_wide_notice("\n".join(seen))
        self.assertEqual(prompt, "Trust this source on this host? Type TRUST claude TEST000001: ")
        self.assertEqual(op.load()["vendors"]["claude"]["channels"][0]["identifier_family"], "")

    def test_a_factory_sample_prompt_is_unchanged(self):
        self.signers["claude"] = "TEST000001"
        code, seen, prompt = self.trust_seen_before_prompt("omnilane resign --trust-origin claude", "TRUST claude TEST000001")
        self.assertEqual(code, 0)
        self.assertEqual(len(seen), 1, seen)
        self.assertRegex(seen[0], r"^omnilane: claude: kind=developer-id, team=TEST000001, identifier=\S+, "
                                  r"path=\S+, Apple-chain=verified$")
        self.assertEqual(prompt, "Trust this source on this host? Type TRUST claude TEST000001: ")
        self.assertNotEqual(op.load()["vendors"]["claude"]["channels"][0]["identifier_family"], "")

    def test_check_and_doctor_explain_a_team_wide_channel(self):
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.command("omnilane resign --trust-origin claude --team TEST000001",
                                      answer="TRUST claude TEST000001"), 0)
        self.command("omnilane resign --check")
        self.assert_team_wide_notice("\n".join(self.printed))
        self.assert_team_wide_notice(self.doctor_output())

    def test_check_and_doctor_add_nothing_for_a_bound_channel(self):
        self.signers["claude"] = "TEST000001"
        self.assertEqual(self.command("omnilane resign --trust-origin claude", answer="TRUST claude TEST000001"), 0)
        self.command("omnilane resign --check")
        for text in ("\n".join(self.printed), self.doctor_output()):
            self.assertIn("identifier_family", text)
            self.assertNotIn("covers every program", text)
            self.assertNotIn("所有程式", text)

    def test_case39_trust_does_not_authorize_dispatch_before_probe(self):
        self.bins["claude"].write_text("updated executable")
        self.signers["claude"] = "TEST000009"
        before = self.live.read_bytes()
        self.assertFalse(self.permitted())
        self.assertEqual(self.command("omnilane resign --trust-origin claude", answer="TRUST claude TEST000009"), 0)
        self.assertEqual(self.live.read_bytes(), before)
        self.assertFalse(self.permitted())
        self.assertEqual(self.sweeps, [])
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)
        self.assertTrue(self.permitted())

    def test_case40_approve_is_one_shot_and_does_not_create_channels(self):
        self.update("claude")
        self.signers["claude"] = "adhoc"
        self.assertEqual(self.command("omnilane resign --approve claude"), 0)
        self.assertFalse(any(c.get("accepts") == "adhoc" for c in op.load()["vendors"]["claude"]["channels"]))
        self.sweeps.clear()
        self.update("claude", "1.3.0")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 20)
        self.assertEqual(self.sweeps, [])

    def test_one_shot_developer_approval_never_becomes_an_implicit_grant(self):
        old_team = self.signers["claude"]
        self.update("claude")
        self.signers["claude"] = "TEST000009"
        self.assertEqual(self.command("omnilane resign --approve claude"), 0)
        channels = op.load()["vendors"]["claude"]["channels"]
        self.assertEqual([c["team_id"] for c in channels], [old_team])
        self.update("claude", "1.3.0")
        self.sweeps.clear()
        self.assertEqual(self.command("omnilane resign --vendor claude"), 20)
        self.assertEqual(self.sweeps, [])

    def test_one_shot_approval_cannot_resurrect_a_revoked_channel(self):
        self.assertEqual(self.command("omnilane resign --revoke-origin claude developer-id"), 0)
        self.update("claude")
        self.assertEqual(self.command("omnilane resign --approve claude"), 0)
        self.assertEqual(op.load()["vendors"]["claude"]["channels"], [])
        self.update("claude", "1.3.0")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 20)

    def test_case41_retry_flag_does_not_relax_source_gate(self):
        self.update("claude")
        self.signers["claude"] = "TEST000009"
        self.assertEqual(self.command("omnilane resign --retry-failed --vendor claude"), 20)
        self.assertEqual(self.sweeps, [])

    def test_case42_approved_source_failed_probe_does_not_repin(self):
        old = self.pinned("claude")
        anchors_before = [e for e in json.loads(self.live.read_text())["evidence"] if e.get("vendor") == "claude"]
        self.bins["claude"].write_text("updated executable")
        # The default carries an approved update without a probe; a whole-vendor
        # re-verification that fails must still leave the old pin in place.
        self.assertEqual(self.command("omnilane resign --vendor claude --full", outcome="unprobeable"), 20)
        self.assertEqual(self.pinned("claude"), old)
        self.assertEqual([e for e in json.loads(self.live.read_text())["evidence"] if e.get("vendor") == "claude"], anchors_before)
        self.assertFalse(self.permitted())

    def test_case43_factory_evidence_cannot_cover_later_adhoc(self):
        self.assertEqual(self.command("omnilane resign --trust-adhoc claude"), 0)
        self.bins["claude"].write_text("factory update")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)
        self.assertTrue(self.permitted())
        self.bins["claude"].write_text("local adhoc update")
        self.signers["claude"] = "adhoc"
        self.assertFalse(self.permitted())
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)
        self.assertTrue(self.permitted())
        # Both updates pass the source gate and are carried; neither costs a probe.
        self.assertEqual(self.sweeps, [])

    def test_case44_manual_daily_and_phase2_gate_agree(self):
        self.assertEqual(self.command("omnilane resign --trust-adhoc claude"), 0)
        for index, kind in enumerate(("TEST000000", "adhoc", "TEST000009", "unsigned", "invalid", "unverifiable")):
            self.signers["claude"] = kind
            self.update("claude", f"2.{index}.0")
            report = resign.detect(json.loads(self.live.read_text()), resign.current_anchors())["claude"]
            direct = op.gate("claude", report["recorded_codesign"], report["recorded_cli_path"],
                             self.facts(self.bins["claude"]), self.bins["claude"])[0]
            self.assertEqual(resign.gate(report, False)[0], direct)
            expected = 0 if direct else 20
            self.assertEqual(self.command("omnilane resign --vendor claude"), expected, kind)
            self.update("claude", f"3.{index}.0")
            self.assertEqual(self.command("omnilane resign --daily --vendor claude"), expected, kind)

    def test_case45_check_doctor_pending_do_not_leak_full_hashes(self):
        self.update("claude")
        self.signers["claude"] = "TEST000009"
        self.assertEqual(self.command("omnilane resign --check --json"), 10)
        check_output = "\n".join(self.printed)
        self.assertIn("origin_channels", check_output)
        self.assertIn("developer-id", check_output)
        self.assertIn("TEST000009", check_output)
        self.assertNotIn(fixture.digest(self.live), check_output)
        self.assertEqual(self.command("omnilane resign --daily --vendor claude"), 20)
        self.assertNotIn(fixture.digest(self.live), status.pending_summary())
        self.assertIn("來源", status.pending_summary())
        # Run doctor's actual helper with fake facts and paths, preserving its output protocol.
        import runpy
        output = io.StringIO()
        with patch.object(sys, "argv", ["overlay_health.py", str(ROOT)]), patch("sys.stdout", output):
            with self.assertRaises(SystemExit) as exit_result:
                runpy.run_path(str(ROOT / "scripts/lib/overlay_health.py"), run_name="__main__")
        self.assertEqual(exit_result.exception.code, 0)
        self.assertIn("origin kind=developer-id", output.getvalue())
        self.assertNotRegex(output.getvalue(), r"\b[0-9a-f]{64}\b")

    def test_trust_location_command_from_guidance_changes_state(self):
        self.signers["claude"] = "script"
        self.update("claude")
        guidance = status.origin_guidance("claude", "origin-unapproved", self.facts(self.bins["claude"]))
        self.assertEqual(self.command(guidance["next_command"]), 0)
        self.assertEqual(self.command("omnilane resign --trust-location claude"), 0)
        self.update("claude", "1.3.0")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)
        self.assertEqual(self.command("omnilane resign --revoke-origin claude script"), 0)
        self.update("claude", "1.4.0")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 20)

    def test_adhoc_guidance_and_revoke_commands_change_state(self):
        self.signers["claude"] = "adhoc"
        self.update("claude")
        guidance = status.origin_guidance("claude", "origin-unapproved", self.facts(self.bins["claude"]))
        self.assertEqual(self.command(guidance["next_command"]), 0)
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)
        self.assertEqual(self.command("omnilane resign --revoke-origin claude adhoc"), 0)
        self.update("claude", "1.3.0")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 20)
        self.assertEqual(self.command("omnilane resign --trust-adhoc claude"), 0)
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)

    def test_invalid_signature_never_accepts_approve(self):
        self.update("claude")
        for kind in ("invalid", "unsigned", "unverifiable"):
            self.signers["claude"] = kind
            self.assertEqual(self.command("omnilane resign --approve claude"), 20)
            self.assertEqual(self.sweeps, [])
            self.assertFalse(op.policy_path().exists())

    def test_bad_origin_file_refuses_all_commands(self):
        op.policy_path().write_text("{}")
        op.policy_path().chmod(0o600)
        before = self.live.read_bytes()
        for command in ("--trust-origin claude", "--trust-adhoc claude", "--revoke-origin claude adhoc"):
            self.assertEqual(self.command("omnilane resign " + command, answer="TRUST claude TEST000000"), 20)
            self.assertEqual(self.live.read_bytes(), before)

    def test_origin_command_cannot_clear_daily_status_without_probes(self):
        self.assertEqual(self.command("omnilane resign --daily --trust-origin claude"), 2)
        self.assertFalse(op.policy_path().exists())
        self.assertEqual(self.command("omnilane resign --team ''"), 2)

    def test_location_guidance_approves_then_trusts_the_new_adhoc_location(self):
        self.assertEqual(self.command("omnilane resign --trust-adhoc claude"), 0)
        self.signers["claude"] = "adhoc"
        self.update("claude", directory=self.base / "new-location")
        guidance = status.origin_guidance("claude", "location-changed", self.facts(self.bins["claude"]))
        self.assertEqual(self.command(guidance["next_command"]), 0)
        self.assertEqual(self.command("omnilane resign --trust-adhoc claude"), 0)
        self.bins["claude"].write_text("another adhoc update at the newly approved location")
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)

    def test_factory_location_and_identifier_guidance_updates_channels(self):
        self.assertEqual(self.command("omnilane resign --trust-origin claude", answer="TRUST claude TEST000000"), 0)
        self.update("claude", directory=self.base / "factory-new-location")
        guidance = status.origin_guidance("claude", "location-changed", self.facts(self.bins["claude"]))
        self.assertEqual(self.command(guidance["next_command"], answer="TRUST claude TEST000000"), 0)
        self.assertEqual(self.command("omnilane resign --vendor claude"), 0)
        original = self.facts
        def changed_identifier(path, runner=None):
            data = original(path, runner)
            if self.vendor_of(Path(path).name) == "claude":
                data["identifier"] = "renamed-product"
            return data
        self.bins["claude"].write_text("factory identifier changed")
        with patch.object(resign.cli_provenance, "facts", changed_identifier):
            guidance = status.origin_guidance("claude", "identifier-changed", changed_identifier(self.bins["claude"]))
            self.assertEqual(self.command(guidance["next_command"], answer="TRUST claude TEST000000"), 0)
            self.assertEqual(self.command("omnilane resign --vendor claude"), 0)

    def test_protected_files_are_byte_identical_to_base(self):
        runners = {str(p.relative_to(ROOT)) for p in (ROOT / "scripts/runners").glob("run-*.sh")}
        self.assertEqual(runners, {p for p in PROTECTED_SHA256 if p.startswith("scripts/runners/")})
        for path, expected in PROTECTED_SHA256.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected, path)

    def test_protected_files_match_base_commit_when_history_is_available(self):
        for path in PROTECTED_SHA256:
            revision = PROTECTED_BLOBS.get(path, PROTECTED_BASE + ":" + path)
            try:
                base = subprocess.run(["git", "show", revision], cwd=ROOT, capture_output=True)
                reason = base.stderr.decode("utf-8", "replace").strip()
            except OSError as error:
                base, reason = None, str(error)
            if base is None or base.returncode != 0:
                self.skipTest("history comparison cannot read {} from the repository: {}".format(
                    revision, reason))
            if path in SNAPSHOT_REBASE_BASE_SHA256:
                self.assertEqual(hashlib.sha256(base.stdout).hexdigest(),
                                 SNAPSHOT_REBASE_BASE_SHA256[path], path)
                self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
                                 PROTECTED_SHA256[path], path)
            else:
                self.assertEqual((ROOT / path).read_bytes(), base.stdout, path)


if __name__ == "__main__":
    unittest.main()
