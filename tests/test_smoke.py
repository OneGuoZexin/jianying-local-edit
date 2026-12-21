"""Exercise the CLI on disposable, synthetic JSON drafts with no media files."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "skills" / "jianying-local-edit" / "scripts" / "jy.py"
MAIN = "draft_content.json"
OLD, NEW = "今天下雨", "今天下雨了。"


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


@unittest.skipUnless(sys.platform == "win32", "The draft editor uses Windows file APIs")
class DraftSmokeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.draft = root / "字幕 草稿"
        self.draft.mkdir()
        self.job = root / "job"
        self.plan = root / "plan.json"
        self.main = self.draft / MAIN
        self.mirror = self.draft / "template-2.tmp"

        caption = {"text": OLD, "styles": [{"range": [0, len(OLD)], "size": 12}]}
        material = {"id": "t1", "type": "text", "content": json.dumps(caption)}
        segment = {
            "id": "s1", "material_id": "t1",
            "target_timerange": {"start": 0, "duration": 1_000_000},
        }
        write_json(self.main, {
            "id": "timeline", "duration": 1_000_000, "fps": 30,
            "tracks": [{"type": "text", "segments": [segment]}],
            "materials": {"texts": [material]},
        })
        self.original = self.main.read_bytes()
        self.mirror.write_bytes(self.original)
        write_json(self.draft / "draft_meta_info.json", {"draft_id": "demo"})
        write_json(self.plan, {"edits": [
            {"op": "subtitle", "segment": "s1", "old": OLD, "text": NEW},
        ]})

    def cli(self, action, *args, error=None):
        cmd = [sys.executable, "-B", "-X", "utf8", CLI, action, "--draft", self.draft]
        if action != "inspect":
            cmd.extend(["--job", self.job])
        result = subprocess.run([*cmd, *args], capture_output=True, env=dict(os.environ, LOCALAPPDATA=str(getattr(self, "local", self.draft.parent))), encoding="utf-8", timeout=30)
        if error is not None:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def stage(self):
        self.cli("prepare")
        self.assertEqual((self.job / "backup" / MAIN).read_bytes(), self.original)
        review = self.cli("stage", "--plan", self.plan)
        self.assertEqual(self.main.read_bytes(), self.original)
        self.assertEqual(self.mirror.read_bytes(), self.original)
        return review["review"]

    def enable_slide(self, ms=500):
        write_json(self.plan, {"edits": [
            {"op": "subtitle", "segment": "s1", "old": OLD, "text": NEW, "rise_ms": ms}
        ]})
        root = self.draft.parent / "local"
        self.local = root
        rid = "6763470111253729803"
        return root / "JianyingPro/User Data/Cache/lyra-cli/material-cache/anim_text" / rid / rid / "preset"

    def test_slide_and_restore(self):
        folder = self.enable_slide()
        folder.mkdir(parents=True)
        for name in ("config.json", "anim.prefab"):
            (folder / name).touch()
        token = self.stage()
        self.cli("apply", "--review", token)
        doc = json.loads(self.main.read_bytes())
        entry, = doc["materials"]["material_animations"]
        self.assertEqual(doc["tracks"][0]["segments"][0]["extra_material_refs"], [entry["id"]])
        motion, = entry["animations"]
        self.assertEqual((motion["name"], motion["duration"], motion["type"]), ("向上滑动", 500000, "in"))
        self.cli("restore", "--review", token)
        self.assertEqual(self.main.read_bytes(), self.original)

    def test_missing_preset(self):
        self.enable_slide()
        self.cli("prepare")
        self.cli("stage", "--plan", self.plan, error="single cached")
        self.assertEqual(self.main.read_bytes(), self.original)

    def test_overlong_slide(self):
        self.enable_slide(1000)
        self.cli("prepare")
        self.cli("stage", "--plan", self.plan, error="Invalid entrance length")

    def test_existing_keyframes(self):
        self.enable_slide()
        doc = json.loads(self.original)
        doc["tracks"][0]["segments"][0]["common_keyframes"] = [{"id": "kf"}]
        for f in (self.main, self.mirror):
            write_json(f, doc)
        self.cli("prepare")
        self.cli("stage", "--plan", self.plan, error="Existing keyframes")

    def test_edit_and_restore(self):
        info = self.cli("inspect", "--start", "0", "--end", "1")
        self.assertEqual(info["tracks"][0]["segments"][0]["value"], OLD)
        token = self.stage()
        self.assertTrue(self.cli("apply", "--review", token)["verified"])
        self.assertEqual(self.main.read_bytes(), self.mirror.read_bytes())
        doc = json.loads(self.main.read_bytes())
        caption = json.loads(doc["materials"]["texts"][0]["content"])
        self.assertEqual(caption["text"], NEW)
        self.assertEqual(caption["styles"], [{"range": [0, len(NEW)], "size": 12}])
        self.assertEqual(doc["tracks"], json.loads(self.original)["tracks"])
        self.assertTrue(self.cli("restore", "--review", token)["verified"])
        self.assertEqual(self.main.read_bytes(), self.original)
        self.assertEqual(self.mirror.read_bytes(), self.original)

    def test_apply_preserves_concurrent_change(self):
        token = self.stage()
        modified = json.loads(self.original)
        modified["fps"] = 25
        write_json(self.main, modified)
        manual = self.main.read_bytes()
        self.cli("apply", "--review", token, error="Draft changed since backup")
        self.assertEqual(self.main.read_bytes(), manual)
        self.assertEqual(self.mirror.read_bytes(), self.original)


if __name__ == "__main__":
    unittest.main()
