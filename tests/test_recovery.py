"""Exercise refusal, partial writes and recovery on disposable plain JSON copies."""

import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import test_smoke
else:
    import test_smoke


@unittest.skipUnless(sys.platform == "win32", "Recovery uses Windows file handles")
class RecoveryTests(unittest.TestCase):
    def fixture(self):
        # Reuse the exact CLI harness, main document and mirror in the smoke suite.
        case = test_smoke.DraftSmokeTest()
        self.addCleanup(case.doCleanups)
        case.setUp()
        return case

    def setUp(self):
        self.case = self.fixture()
        self.token = self.case.stage()

    def assert_documents(self, expected):
        self.assertEqual(self.case.main.read_bytes(), expected)
        self.assertEqual(self.case.mirror.read_bytes(), expected)

    def test_wrong_review(self):
        self.case.cli("apply", "--review", "invalid", error="Wrong review token")
        self.assert_documents(self.case.original)

    def test_job_belongs_to_another_copy(self):
        other = self.fixture()
        token = other.stage()
        self.case.job = other.job
        self.case.cli("apply", "--review", token, error="Wrong job for this draft path")
        self.assert_documents(self.case.original)
        self.assertEqual(other.main.read_bytes(), other.original)
        self.assertEqual(other.mirror.read_bytes(), other.original)

    def test_changed_staged_file(self):
        c = self.case
        (c.job / "staged" / c.main.name).write_bytes(b"{}")
        c.cli("apply", "--review", self.token, error="Staged changes no longer match review")
        self.assert_documents(c.original)

    def test_changed_backup(self):
        c = self.case
        (c.job / "backup" / c.main.name).write_bytes(b"{}")
        c.cli("apply", "--review", self.token, error="Backup changed")
        self.assert_documents(c.original)

    def test_preserve_edits_after_apply(self):
        c = self.case
        self.assertTrue(c.cli("apply", "--review", self.token)["verified"])
        edited = json.loads(c.main.read_bytes())
        edited["fps"] = 25
        for path in (c.main, c.mirror):
            test_smoke.write_json(path, edited)
        manual = c.main.read_bytes()
        c.cli("restore", "--review", self.token, error="Unrelated changes detected")
        self.assert_documents(manual)
        self.assertEqual((c.job / "backup" / c.main.name).read_bytes(), c.original)

    def test_busy_document(self):
        c = self.case
        with c.main.open("rb"):
            c.cli("apply", "--review", self.token, error="File busy or unavailable")
        self.assert_documents(c.original)

    def test_restore_when_only_mirror_was_written(self):
        c = self.case
        c.mirror.write_bytes((c.job / "staged" / c.mirror.name).read_bytes())
        self.assertNotEqual(c.main.read_bytes(), c.mirror.read_bytes())
        self.assertTrue(c.cli("restore", "--review", self.token)["verified"])
        self.assert_documents(c.original)

    def test_interrupted_second_write_reverts_first(self):
        # Inject a catchable interruption between real file writes. This does
        # not simulate a killed process or a power outage.
        c = self.case
        scripts = str(Path(test_smoke.CLI).parent)
        with patch.object(sys, "path", [scripts, *sys.path]):
            import jy

        published = []
        original_publish = jy.publish_file

        def interrupt_before_second(src, dst, oldhash, newhash):
            published.append(dst)
            if len(published) == 2:
                self.assertNotEqual(c.mirror.read_bytes(), c.original)
                self.assertEqual(c.main.read_bytes(), c.original)
                raise KeyboardInterrupt("injected stop")
            return original_publish(src, dst, oldhash, newhash)

        with patch.dict(os.environ, LOCALAPPDATA=str(c.draft.parent)), \
                patch.object(jy, "publish_file", side_effect=interrupt_before_second):
            with self.assertRaisesRegex(KeyboardInterrupt, "injected stop"):
                jy.commit(c.draft, c.job, self.token)
        self.assertEqual(published, [c.mirror, c.main, c.mirror])
        self.assert_documents(c.original)
        journal, = c.job.glob("transaction-*.jsonl")
        last = journal.read_text(encoding="utf-8").splitlines()[-1]
        self.assertTrue(json.loads(last)["reverted"])
        self.assertEqual((c.job / "backup" / c.main.name).read_bytes(), c.original)


if __name__ == "__main__":
    unittest.main()
