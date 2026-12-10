"""Run reproducible behavior checks through both labs' real CLIs."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent


class Lab(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)

    def command(self, script, args, expected=0):
        run = subprocess.run(
            [sys.executable, str(HERE / script), *map(str, args)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(run.returncode, expected, run.stderr or run.stdout)
        return json.loads(run.stdout) if expected == 0 else run


class GoalLab(Lab):
    def cli(self, *args, expected=0):
        return self.command("goal_agent.py", ["--db", self.work / "goal.sqlite", *args], expected)

    def intake(self, case, owner="alice", evidence="lead"):
        self.cli("set-case", case, "--owner", owner, "--evidence", evidence)
        self.cli("enqueue", case, "--case", case, "--due", 0)

    def tick(self, now=0, *options):
        return self.cli("tick", "--now", now, *options)

    def test_review_changes_fresh_run_and_remains_scoped(self):
        self.intake("baseline")
        self.assertEqual(self.tick()["outcome"], "drafted")
        self.cli("propose", "lesson", "--from-event", "baseline", "--by", "bob", expected=2)
        self.cli("propose", "lesson", "--from-event", "baseline", "--by", "alice")

        self.intake("pending")
        self.assertEqual(self.tick()["outcome"], "drafted")
        self.cli("review", "lesson", "approve", "--by", "alice", expected=2)
        approved = self.cli("review", "lesson", "approve", "--by", "reviewer")["review"]

        self.intake("treated")
        treated = self.tick()
        self.assertEqual((treated["outcome"], treated["review"]), ("scheduled", approved))

        self.intake("ablation")
        ablation = self.tick(0, "--ignore-memory")
        self.assertEqual((ablation["outcome"], ablation["review"]), ("drafted", None))

        self.intake("control", "bob")
        control = self.tick()
        self.assertEqual((control["outcome"], control["review"]), ("drafted", None))

        self.assertEqual(self.tick(9), {"status": "idle"})
        self.cli("set-case", "treated", "--owner", "alice", "--evidence", "verified")
        followup = self.tick(10)
        self.assertEqual(
            (followup["event"], followup["outcome"], followup["evidence"]),
            ("followup:treated", "drafted", "verified"),
        )
        self.cli("review", "lesson", "revoke", "--by", "reviewer")
        self.intake("revoked")
        revoked = self.tick()
        self.assertEqual((revoked["outcome"], revoked["review"]), ("drafted", None))
        self.assertTrue(self.cli("enqueue", "treated", "--case", "treated", "--due", 0)["duplicate"])
        self.cli("enqueue", "treated", "--case", "baseline", "--due", 0, expected=2)
        self.assertEqual(self.tick(20), {"status": "idle"})
        self.assertEqual(len(self.cli("show")["drafts"]), 6)

    def test_no_evidence_has_one_followup_and_zero_drafts(self):
        self.intake("missing", evidence="absent")
        self.assertEqual(self.tick()["outcome"], "scheduled")
        self.assertEqual(self.tick(10)["outcome"], "bound-reached")
        self.assertEqual(self.tick(100), {"status": "idle"})
        self.assertEqual(self.cli("show")["drafts"], [])


class ApprovalLab(Lab):
    def cli(self, *args, thread="release", expected=0):
        return self.command(
            "approval_graph.py", ["--workdir", self.work, "--thread", thread, *args], expected,
        )

    def test_process_crash_after_effect_does_not_duplicate(self):
        started = self.cli("start", "--draft", "Verified release note.")
        waiting = self.cli("show")
        self.assertEqual(started, waiting)
        self.assertEqual(waiting["effects"], [])
        proposal = waiting["pending"][0]["proposal"]
        self.cli("resume", "--proposal", proposal, "--by", "alice", "approve", expected=2)
        self.cli("resume", "--proposal", "wrong", "--by", "reviewer", "approve", expected=2)
        self.assertEqual(self.cli("show"), waiting)

        crash = self.cli(
            "resume", "--proposal", proposal, "--by", "reviewer",
            "approve", "--crash-after-write", expected=86,
        )
        self.assertIn("Draft committed", crash.stdout)
        after_crash = self.cli("show")
        self.assertEqual(after_crash["next"], ["record"])
        self.assertEqual(len(after_crash["effects"]), 1)
        self.assertEqual(after_crash["state"]["approval"]["decision"], "approve")
        recovered = self.cli("recover")
        self.assertEqual(recovered["state"]["result"], "already-recorded")
        self.assertEqual(recovered["effects"], after_crash["effects"])
        self.assertEqual(recovered["next"], [])
        self.assertEqual(self.cli("show"), recovered)

    def test_rejection_is_terminal_without_an_effect(self):
        state = self.cli("start", "--draft", "Hold this draft.", thread="hold")
        proposal = state["pending"][0]["proposal"]
        result = self.cli("resume", "--proposal", proposal, "--by", "reviewer", "reject", thread="hold")
        self.assertEqual(result["state"]["result"], "rejected")
        self.assertEqual(result["effects"], [])
        self.assertEqual(result["next"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
