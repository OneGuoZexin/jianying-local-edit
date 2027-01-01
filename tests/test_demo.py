"""Verify each public exercise against explicit expected output, independent of the plan."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "jianying-local-edit" / "scripts"
BUNDLE = SCRIPTS.parent / "demo"
MAIN, META = "draft_content.json", "draft_meta_info.json"
PROBE_CASES = {"13", "14", "15", "16", "17", "18", "20"}
INTRO = ("进入轨道", 200, 1800)
OUTRO = ("下次在见", 4200, 5800)


@dataclass(frozen=True)
class Timeline:
    # Caption start and exclusive end in milliseconds. Audio length is a duration.
    captions: tuple = (INTRO, OUTRO)
    video: str = "orbit.mp4"
    audio: str = "pulse.wav"
    gain: float = 0.8
    audio_start: int = 0
    source_start: int = 0
    length: int = 5500


EXPECTED = {
    "01": Timeline((INTRO, ("下次再见", 4200, 5800))),
    "02": Timeline((("进入轨道\nEntering orbit", 200, 1800), OUTRO)),
    "03": Timeline((INTRO, ("再次交会", 2200, 3800), OUTRO)),
    "04": Timeline((INTRO, ("二", 1800, 2400), ("一", 2400, 3000), OUTRO)),
    "05": Timeline((("第一圈", 200, 1800), ("第二圈", 2200, 3800), OUTRO)),
    "06": Timeline((("进入轨道", 200, 2400), OUTRO)),
    "07": Timeline((INTRO, ("下次在见", 5000, 6000))),
    "08": Timeline((("看那颗星", 200, 1400), ("正沿轨道运行", 1400, 3200), OUTRO)),
    "09": Timeline(audio_start=100),
    "10": Timeline(gain=0.4),
    "11": Timeline((("第一次交会", 200, 1800), ("第二次交会", 2300, 3700),
                    ("第三次交会", 4200, 5800)), gain=0),
    "12": Timeline((("进入轨道", 0, 800), ("下次在见", 5200, 6000))),
    "13": Timeline(video="tide.mp4"),
    "14": Timeline(audio="drop.wav"),
    "15": Timeline(audio="drop.wav", source_start=200),
    "16": Timeline(video="tide.mp4", audio="drop.wav", audio_start=4000,
                   source_start=4000, length=2000),
    "17": Timeline(audio="drop.wav", gain=0.35),
    "18": Timeline((("先听一滴水", 500, 1500), OUTRO), audio="drop.wav",
                   audio_start=500, source_start=4500, length=1000),
    "19": Timeline((("Follow the light", 800, 1600), ("Watch the arc", 2800, 3600),
                    ("One last pass", 4800, 5600))),
    "20": Timeline((("第一滴", 400, 1700), ("涟漪散开", 2600, 4000),
                    ("水面又静了", 5200, 6000)), video="tide.mp4", audio="drop.wav", gain=0.65),
}


def files(directory):
    return {p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()}


def media_hashes(directory):
    return {name: hashlib.sha256((directory / name).read_bytes()).digest()
            for name in ("orbit.mp4", "pulse.wav", "tide.mp4", "drop.wav")}


@unittest.skipUnless(sys.platform == "win32", "The demo uses Windows file handles")
class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            import demo
        cls.demo = demo

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "演示 副本"
        self.copy = self.work / "copy"
        env = patch.dict(os.environ, LOCALAPPDATA=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        self.template = files(BUNDLE / "project")
        self.media = media_hashes(BUNDLE / "media")

    def tearDown(self):
        self.assertEqual(files(BUNDLE / "project"), self.template)
        self.assertEqual(media_hashes(BUNDLE / "media"), self.media)

    def cli(self, *args, error=None):
        env = dict(os.environ, PATH="", PYTHONPATH="")
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", SCRIPTS / "demo.py", *args],
            cwd=self.root, env=env, encoding="utf-8", capture_output=True, timeout=45,
        )
        if error is not None:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_catalog_and_dependencies(self):
        lines = self.cli("list").splitlines()
        self.assertEqual([line.split()[0] for line in lines], list(EXPECTED))
        self.assertEqual({line.split()[0] for line in lines if "[ffprobe]" in line}, PROBE_CASES)
        self.assertEqual(len(set(EXPECTED.values())), 20)

    def test_no_ffprobe(self):
        self.cli("run", "13", "--work", self.work, error="Missing ffprobe")
        self.assertFalse(self.work.exists())
        result = json.loads(self.cli("run", "01", "--work", self.work))
        for flag in ("preview_unchanged", "applied", "restored", "byte_identical"):
            self.assertIs(result[flag], True)
        self.assertEqual(files(self.copy), files(self.work / "job" / "backup"))

    def test_boolean_is_not_a_gain(self):
        row = self.demo.cases()["10"]
        row["edits"][0]["gain"] = True
        with self.assertRaisesRegex(ValueError, "Gain out of range"):
            self.demo.preview(self.work, row)
        self.assertEqual(files(self.copy), files(self.work / "job" / "backup"))
        self.assertFalse((self.work / "job/review.json").exists())

    def test_wrong_review(self):
        self.cli("preview", "01", "--work", self.work)
        before = files(self.copy)
        self.cli("apply", "--work", self.work, "--review", "invalid", error="Wrong review")
        self.assertEqual(files(self.copy), before)

    def test_existing_work_is_preserved(self):
        self.work.mkdir()
        (self.work / "keep.txt").write_bytes(b"existing data")
        self.cli("preview", "01", "--work", self.work, error="Use a new --work")
        self.assertEqual(list(self.work.iterdir()), [self.work / "keep.txt"])
        self.assertEqual((self.work / "keep.txt").read_bytes(), b"existing data")

    def assert_range(self, actual, start, duration):
        self.assertEqual((actual.get("start", 0), actual["duration"]), (start * 1000, duration * 1000))

    def assert_timeline(self, documents, expected):
        doc, meta = (json.loads(documents[name]) for name in (MAIN, META))
        self.assertEqual(doc["id"], meta["draft_id"])
        self.assertNotEqual(doc["id"], json.loads(self.template[MAIN])["id"])
        self.assertEqual((doc["fps"], doc["duration"]), (30, 6_000_000))
        self.assertEqual([t["type"] for t in doc["tracks"]], ["video", "audio", "text"])
        (shot,), (sound,), captions = (t["segments"] for t in doc["tracks"])
        self.assert_range(shot["target_timerange"], 0, 6000)
        self.assert_range(shot["source_timerange"], 0, 6000)
        self.assert_range(sound["target_timerange"], expected.audio_start, expected.length)
        self.assert_range(sound["source_timerange"], expected.source_start, expected.length)
        self.assertEqual((shot["volume"], sound["volume"]), (1, expected.gain))

        library = {m["id"]: m for group in meta["draft_materials"] for m in group["value"]}
        self.assertEqual(len(library), 2)
        for segment, group, name_field, name in (
            (shot, "videos", "material_name", expected.video),
            (sound, "audios", "name", expected.audio),
        ):
            material, = doc["materials"][group]
            self.assertEqual(material["id"], segment["material_id"])
            entry = library[material["local_material_id"]]
            self.assertEqual((material[name_field], entry["extra_info"]), (name, name))
            path = (self.work / "media" / name).as_posix()
            self.assertEqual((material["path"], entry["file_Path"]), (path, path))

        texts = {mat["id"]: json.loads(mat["content"]) for mat in doc["materials"]["texts"]}
        self.assertEqual(len(captions), len(expected.captions))
        self.assertEqual(len({s["id"] for s in captions}), len(captions))
        self.assertEqual(len(texts), len(captions))
        self.assertEqual({s["material_id"] for s in captions}, set(texts))
        original = json.loads(self.template[MAIN])["tracks"][2]["segments"]
        self.assertEqual([captions[0]["id"], captions[-1]["id"]], [s["id"] for s in original])
        for segment, (text, start, end) in zip(captions, expected.captions):
            self.assert_range(segment["target_timerange"], start, end - start)
            content = texts[segment["material_id"]]
            self.assertEqual(content["text"], text)
            style, = content["styles"]
            self.assertEqual((style["range"], style["size"]), ([0, len(text)], 8))

    def exercise(self, case):
        expected = EXPECTED[case]
        result = self.demo.preview(self.work, self.demo.cases()[case])
        before = files(self.work / "job" / "backup")
        self.assertEqual(set(before), {MAIN, META})
        self.assertEqual(files(self.copy), before)
        self.assert_timeline(before, Timeline())
        self.assertTrue(result["preview_unchanged"])
        self.assertEqual(result["diff"]["unresolved_paths"], [])
        token = result["review"]
        summary = (self.work / "preview.txt").read_text(encoding="utf-8-sig")
        self.assertIn("review = " + token, summary)
        staged = files(self.work / "job" / "staged")
        self.assert_timeline({**before, **staged}, expected)
        self.assertNotEqual(before[MAIN], staged[MAIN])
        if expected.gain != 0.8:
            volume, = [edit for edit in result["edits"] if edit["op"] == "volume"]
            self.assertEqual((volume["before_gain"], volume["after_gain"]), (0.8, expected.gain))
        applied = self.demo.publish(self.work, token)
        self.assertEqual((applied["mode"], applied["verified"]), ("apply", True))
        self.assertEqual(files(self.copy), {**before, **staged})
        self.assert_timeline(files(self.copy), expected)
        restored = self.demo.publish(self.work, token, restore=True)
        self.assertEqual((restored["mode"], restored["verified"], restored["byte_identical"]),
                         ("restore", True, True))
        self.assertEqual(files(self.copy), before)
        self.assertEqual(media_hashes(self.work / "media"), self.media)


def case_test(case):
    def test(self):
        self.exercise(case)
    test.__name__ = "test_case_" + case
    if case in PROBE_CASES and not shutil.which("ffprobe"):
        return unittest.skip("ffprobe required for media replacement")(test)
    return test


# Separate methods give each exercise a clean workspace and independent skip count.
for number in EXPECTED:
    setattr(DemoTests, "test_case_" + number, case_test(number))


if __name__ == "__main__":
    unittest.main()
