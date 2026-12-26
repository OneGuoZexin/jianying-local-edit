"""No network access. Exercise mate.py using short, synthetic local assets only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "jianying-local-edit" / "scripts"


@unittest.skipUnless(sys.platform == "win32", "Windows x64 only")
class MatePortableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS))
        import mate_setup
        sys.path.pop(0)
        if not mate_setup.home().exists():
            raise unittest.SkipTest("Run mate_setup.py to test the optional builder")
        cls.home = mate_setup.verify(mate_setup.home())
        if not shutil.which("ffmpeg"):
            raise unittest.SkipTest("FFmpeg required for synthetic test media")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name).resolve()
        cls.video = cls.root / "测试 画面.mp4"
        cls.audio = cls.root / "静音.wav"
        for source, dest in [("testsrc2=size=320x240:rate=30", cls.video),
                             ("anullsrc=r=48000:cl=stereo", cls.audio)]:
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-n", "-f", "lavfi", "-i",
                            source, "-t", "3", dest], check=True, timeout=30)

    def setUp(self):
        self.folder = self.root / self._testMethodName
        self.folder.mkdir()
        self.dest = self.folder / "新草稿"
        self.plan = dict(width=320, height=240, fps=30,
                         clips=[dict(path=str(self.video), start=0, duration=3)],
                         audio=[dict(path=str(self.audio), start=0, duration=2)],
                         captions=[dict(text="普通字幕", start=0, duration=1)])
        self.env = dict(os.environ, JY_MATE_HOME=str(self.home))
        self.env.pop("JY_MATE_MASK_TEMPLATE", None)
        self.env["LOCALAPPDATA"] = str(self.folder)

    def cli(self, *args, expected=None, script="mate.py"):
        p = subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", SCRIPTS / script, *args],
                           capture_output=True, encoding="utf8", env=self.env, timeout=45)
        if expected:
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(expected, p.stderr)
        else:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)

    def build(self, expected=None):
        p = self.folder / "plan.json"
        p.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf8")
        return self.cli("build", p, self.dest, expected=expected)

    def test_catalog_and_search(self):
        self.assertEqual(len(self.cli("doctor")["catalogs"]), 14)
        self.assertGreater(self.cli("search", "sticker", "雨")["total"], 0)
        flower = self.cli("search", "flower", "立体综艺花字", "--free")
        self.assertIs(flower["items"][0]["vip"], False)

    def test_missing_installation(self):
        self.env["JY_MATE_HOME"] = str(self.folder / "empty")
        self.cli("doctor", expected="mate_setup.py")

    def test_write_read_and_refuse_overwrite(self):
        self.assertEqual(self.build()["tracks"], 3)
        content = self.dest / "draft_content.json"
        original = content.read_bytes()
        doc = json.loads(original)
        meta = json.loads((self.dest / "draft_meta_info.json").read_bytes())
        self.assertEqual(doc["id"], meta["draft_id"])
        self.assertEqual(doc["duration"], 3_000_000)
        self.assertEqual(len(meta["draft_materials"][0]["value"]), 2)
        if (SCRIPTS / "jy.py").exists():
            inspected = self.cli("inspect", "--draft", self.dest, "--start", "0", script="jy.py")
            self.assertEqual(inspected["format"], "utf-8")
            self.assertEqual(len(inspected["tracks"]), 3)
        self.build(expected="禁止覆盖")
        self.assertEqual(content.read_bytes(), original)

    def add_rectangle(self):
        self.plan["clips"][0]["mask"] = {
            "type": "矩形", "size": 0.65, "rect_width": 0.8,
            "keys": [{"t": 0, "center_x": -25, "width": 160}, {"t": 2, "center_x": 25, "width": 220}]}

    def test_mask_caption_and_flower_structure(self):
        self.add_rectangle()
        # A dummy directory and ID validate JSON wiring only. No Jianying resources are bundled.
        fixture = self.folder / "rectangle.json"
        fixture.write_text(json.dumps(dict(type="mask", resource_type="rectangle", name="矩形",
                                           path=str(self.folder), resource_id="synthetic-id",
                                           unused_private_field="omit")), encoding="utf-8")
        self.plan["mask_template"] = str(fixture)
        self.plan["captions"] = [dict(text="关键词高亮", highlight="关键词", start=0, duration=1.5, intro="冲屏位移"),
                                 dict(text="原生花字", flower="立体综艺花字", start=1.5, duration=1.5)]
        self.build()
        doc = json.loads((self.dest / "draft_content.json").read_bytes())
        materials = doc["materials"]
        mask = materials["common_mask"][0]
        self.assertNotIn("unused_private_field", mask)
        self.assertEqual(mask["resource_id"], "synthetic-id")
        video = next(t for t in doc["tracks"] if t["type"] == "video")["segments"][0]
        self.assertIn(mask["id"], video["extra_material_refs"])
        keys = video["common_keyframes"]
        self.assertEqual({k["property_type"] for k in keys}, {"KFTypeCommonMaskPositionX", "KFTypeCommonMaskSizeWidth"})
        for key in keys:
            self.assertEqual(key["material_id"], mask["constant_material_id"])
            self.assertEqual(len(key["keyframe_list"]), 2)
        first, second = [json.loads(entry["content"]) for entry in materials["texts"]]
        self.assertEqual([s["range"] for s in first["styles"]], [[0, 3], [3, 5]])
        self.assertTrue(second["styles"][0]["effectStyle"]["id"])

    def test_template_from_plain_draft(self):
        self.add_rectangle()
        mask = dict(type="mask", resource_type="rectangle", resource_id="fixture",
                    path=str(self.folder), private_note="not for export")
        p = self.folder / "draft_content.json"
        self.plan["mask_template"] = str(p)
        p.write_text(json.dumps({"materials": {"common_mask": [mask, mask]}}), encoding="utf8")
        self.build(expected="一个矩形")
        self.assertFalse(self.dest.exists())
        p.write_text(json.dumps({"materials": {"common_mask": [mask]}}), encoding="utf8")
        self.build()
        found = json.loads((self.dest / "draft_content.json").read_bytes())["materials"]["common_mask"][0]
        self.assertNotIn("private_note", found)
        self.assertEqual(found["resource_id"], "fixture")

    def test_continue_caption_then_restore(self):
        self.build()
        content = self.dest / "draft_content.json"
        before = content.read_bytes()
        job = self.folder / "job"
        editor = lambda op, *extra: self.cli(op, "--draft", self.dest, *extra, script="jy.py")
        data = editor("inspect", "--start", "0")
        source = next(track for track in data["tracks"] if track["kind"] == "text")["segments"][0]
        plan = self.folder / "edit.json"
        plan.write_text(json.dumps({"edits": [
            {"op": "subtitle", "segment": source["id"], "old": source["value"], "text": "新字幕"},
            {"op": "insert_subtitle", "segment": source["id"], "old": "新字幕", "text": "第二句",
             "frames": [33, 60]}]}), encoding="utf8")
        editor("prepare", "--job", job)
        stage = editor("stage", "--job", job, "--plan", plan)
        self.assertEqual(before, content.read_bytes())
        self.assertTrue(editor("apply", "--job", job, "--review", stage["review"])["verified"])
        after = editor("inspect", "--start", "0")
        captions = next(track for track in after["tracks"] if track["kind"] == "text")["segments"]
        self.assertEqual([item["value"] for item in captions], ["新字幕", "第二句"])
        self.assertTrue(editor("restore", "--job", job, "--review", stage["review"])["verified"])
        self.assertEqual(before, content.read_bytes())

    @unittest.skipUnless(shutil.which("ffprobe"), "ffprobe required for media replacement")
    def test_extract_music_wav_replace_gain_and_restore(self):
        self.build()
        content = self.dest / "draft_content.json"
        meta = self.dest / "draft_meta_info.json"
        original = (content.read_bytes(), meta.read_bytes())
        before = json.loads(original[0])
        old = before["materials"]["audios"][0]
        self.assertEqual(old["type"], "extract_music")
        segment = next(t for t in before["tracks"] if t["type"] == "audio")["segments"][0]
        job = self.folder / "job"
        plan = self.folder / "audio-edit.json"
        new = self.folder / "新拟音.WAV"

        def edit(op, *args):
            return self.cli(op, "--draft", self.dest, "--job", job, *args, script="jy.py")

        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-n", "-f", "lavfi",
                        "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", new], check=True, timeout=30)
        plan.write_text(json.dumps({"edits": [
            {"op": "replace", "segment": segment["id"], "old": self.audio.name, "path": str(new)},
            {"op": "volume", "segment": segment["id"], "old": new.name, "gain": 0.5},
        ]}), encoding="utf8")
        edit("prepare")
        stage = edit("stage", "--plan", plan)
        self.assertEqual((content.read_bytes(), meta.read_bytes()), original)
        self.assertTrue(edit("apply", "--review", stage["review"])["verified"])
        after = json.loads(content.read_bytes())
        current = after["materials"]["audios"][0]
        self.assertEqual(current["type"], old["type"])
        self.assertEqual(Path(current["path"]), new)
        self.assertEqual(current["name"], new.name)
        self.assertEqual(after["materials"]["texts"], before["materials"]["texts"])
        updated = next(t for t in after["tracks"] if t["type"] == "audio")["segments"][0]
        self.assertEqual(updated["target_timerange"], segment["target_timerange"])
        self.assertEqual(updated["volume"], 0.5)
        pool = json.loads(meta.read_bytes())["draft_materials"][0]["value"]
        linked = next(item for item in pool if item["id"] == current["local_material_id"])
        self.assertEqual(Path(linked["file_Path"]), new)
        self.assertTrue(edit("restore", "--review", stage["review"])["verified"])
        self.assertEqual((content.read_bytes(), meta.read_bytes()), original)

    @unittest.skipUnless(shutil.which("ffprobe"), "ffprobe required for media replacement")
    def test_extract_music_rejects_wrong_audio_format(self):
        self.build()
        content = self.dest / "draft_content.json"
        before = content.read_bytes()
        doc = json.loads(before)
        audio = next(t for t in doc["tracks"] if t["type"] == "audio")["segments"][0]
        for rate, channels in [(44100, "stereo"), (48000, "mono")]:
            with self.subTest(rate=rate, channels=channels):
                job = self.folder / f"job-{rate}"
                new = self.folder / f"bad-{rate}.wav"
                subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-n", "-f", "lavfi",
                                "-i", f"anullsrc=r={rate}:cl={channels}", "-t", "2", new], check=True, timeout=30)
                plan = self.folder / f"edit-{rate}.json"
                plan.write_text(json.dumps({"edits": [
                    {"op": "replace", "segment": audio["id"], "old": self.audio.name, "path": str(new)},
                ]}), encoding="utf8")
                self.cli("prepare", "--draft", self.dest, "--job", job, script="jy.py")
                self.cli("stage", "--draft", self.dest, "--job", job, "--plan", plan, script="jy.py",
                         expected="Audio format changed")
                self.assertEqual(content.read_bytes(), before)

    def test_mask_missing_does_not_create_draft(self):
        self.add_rectangle()
        self.build(expected="mask_template")
        self.assertFalse(self.dest.exists())
        fixture = self.folder / "missing.json"
        fixture.write_text(json.dumps(dict(type="mask", resource_type="rectangle", path=str(self.folder / "absent"),
                                           resource_id="synthetic-id")), encoding="utf-8")
        self.env["JY_MATE_MASK_TEMPLATE"] = str(fixture)
        self.build(expected="资源目录不存在")
        self.assertFalse(self.dest.exists())

    def test_bad_asset_and_caption_are_rejected(self):
        self.plan["captions"][0]["highlight"] = "不存在"
        self.build(expected="高亮词不存在")
        self.plan["clips"][0]["path"] = "https://example.invalid/never-download.mp4"
        self.build(expected="本机绝对路径")
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
