"""Plain capcut-mate caption regression tests. No client, cache or media needed."""
import json
import os
import tempfile
from copy import deepcopy
from unittest.mock import patch
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "jianying-local-edit" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from edits import apply_plan


def fixture():
    content = {"text": "原文", "styles": [{"range": [0, 2], "size": 8}]}
    material = {"id": "title", "type": "text", "content": json.dumps(content),
                "base_content": "", "words": {"end_time": [], "start_time": [], "text": []}}
    blank = {"id": "ref", "type": "sticker_animation", "multi_language_current": "none",
             "animations": []}
    segment = {"id": "caption", "material_id": "title", "extra_material_refs": ["ref"],
               "target_timerange": {"start": 0, "duration": 1_000_000}}
    doc = {"fps": 30, "duration": 3_000_000,
           "materials": {"texts": [material], "material_animations": [blank]},
           "tracks": [{"type": "text", "segments": [segment]}]}
    return SimpleNamespace(doc=doc, mapping=None)


def change(draft, insert=False):
    action = "insert_subtitle" if insert else "subtitle"
    return apply_plan(draft, {"edits": [{"op": action, "segment": "caption", "old": "原文",
                                        "text": "替换后", "frames": [30, 60] if insert else [0, 30]}]})


class PlainMateCaptionTests(unittest.TestCase):
    def test_edit_empty_word_arrays(self):
        d = fixture()
        change(d)
        content = json.loads(d.doc["materials"]["texts"][0]["content"])
        self.assertEqual(content["text"], "替换后")
        self.assertEqual(content["styles"][0]["range"], [0, 3])

    def test_insert_clones_empty_animation(self):
        d = fixture()
        change(d, True)
        original, inserted = d.doc["tracks"][0]["segments"]
        self.assertEqual(original["extra_material_refs"], ["ref"])
        self.assertNotEqual(inserted["material_id"], original["material_id"])
        self.assertNotEqual(inserted["extra_material_refs"], ["ref"])
        first, second = d.doc["materials"]["material_animations"]
        self.assertEqual(inserted["extra_material_refs"], [second["id"]])
        self.assertEqual(second, dict(first, id=second["id"]))

    def test_protect_timed_or_unfamiliar_text(self):
        for field, value in [
            ("words", {"start_time": [0], "end_time": [10], "text": ["原"]}),
            ("current_words", {"start_time": [], "end_time": [1], "text": []}),
            ("words", {"start_time": [], "end_time": [], "text": [], "unknown": []}),
            ("base_content", "original"),
        ]:
            with self.subTest(field=field, value=value):
                d = fixture()
                d.doc["materials"]["texts"][0][field] = value
                with self.assertRaisesRegex(ValueError, "Timed words"):
                    change(d)

    def test_protect_active_or_unknown_references(self):
        for extra in [{"animations": [{"duration": 500000}]}, {"type": "unknown"},
                      {"unknown": ""}, {"multi_language_current": "cn"}]:
            with self.subTest(extra=extra):
                d = fixture()
                d.doc["materials"]["material_animations"][0].update(extra)
                with self.assertRaisesRegex(ValueError, "simple text template"):
                    change(d, True)

    def test_protect_keyframes_and_multiple_refs(self):
        for extra in [{"extra_material_refs": ["ref", "other"]}, {"common_keyframes": [{}]},
                      {"keyframe_refs": ["x"]}]:
            with self.subTest(extra=extra):
                d = fixture()
                d.doc["tracks"][0]["segments"][0].update(extra)
                with self.assertRaisesRegex(ValueError, "simple text template"):
                    change(d, True)


class NativeCaptionAnimationTests(unittest.TestCase):
    def apply(self, draft):
        return apply_plan(draft, {"edits": [{"op": "subtitle", "segment": "caption",
                           "old": "原文", "text": "替换后", "rise_ms": 500}]})

    def test_rise_reuses_one_unshared_empty_slot(self):
        draft = fixture()
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, LOCALAPPDATA=temp):
            rid = "6763470111253729803"
            preset = Path(temp) / "JianyingPro/User Data/Cache/lyra-cli/material-cache/anim_text" / rid / rid / "fixture"
            preset.mkdir(parents=True)
            for name in ("anim.prefab", "config.json"):
                (preset / name).touch()
            self.apply(draft)
        slot, = draft.doc["materials"]["material_animations"]
        self.assertEqual(slot["id"], "ref")
        self.assertEqual(slot["animations"][0]["duration"], 500000)
        self.assertEqual(draft.doc["tracks"][0]["segments"][0]["extra_material_refs"], ["ref"])

    def test_reject_shared_empty_slot(self):
        draft = fixture()
        track = draft.doc["tracks"][0]["segments"]
        material = deepcopy(draft.doc["materials"]["texts"][0])
        material["id"] = "other"
        draft.doc["materials"]["texts"].append(material)
        track.append(dict(track[0], id="seg2", material_id="other",
                          target_timerange={"start": 1000000, "duration": 1000000}))
        with self.assertRaisesRegex(ValueError, "Shared animation"):
            self.apply(draft)

    def test_reject_existing_or_unrecognized_animation(self):
        for metadata in ({"animations": [{"name": "原有动画"}]}, {"unknown": True}):
            draft = fixture()
            draft.doc["materials"]["material_animations"][0].update(metadata)
            with self.assertRaisesRegex(ValueError, "Existing animation"):
                self.apply(draft)


if __name__ == "__main__":
    unittest.main()
