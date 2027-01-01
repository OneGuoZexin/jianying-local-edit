"""Rebuild the portable example using the verified optional builder and our own media."""
import json
from pathlib import Path
import re
import sys
import tempfile
import uuid

SKILL = Path(__file__).resolve().parents[1] / "skills" / "jianying-local-edit"
sys.path.insert(0, str(SKILL / "scripts"))
import mate  # noqa: E402

MEDIA = SKILL / "demo" / "media"
OUT = MEDIA.parent / "project"
PLAN = {
    "width": 1280, "height": 720, "fps": 30,
    "clips": [{"path": str(MEDIA / "orbit.mp4"), "start": 0, "duration": 6}],
    "audio": [{"path": str(MEDIA / "pulse.wav"), "start": 0, "duration": 5.5, "volume": 0.8}],
    "captions": [
        {"text": "进入轨道", "start": 0.2, "duration": 1.6},
        {"text": "下次在见", "start": 4.2, "duration": 1.6},
    ],
}


def build():
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "Orbit"
        mate.build(PLAN, dest)
        doc, meta = [mate.read_json(dest / name) for name in (mate.MAIN, mate.META)]
    for group in ("videos", "audios"):
        for item in doc["materials"][group]:
            item["path"] = "media/" + Path(item["path"]).name
    for text in doc["materials"]["texts"]:
        text["font_path"] = ""
        content = json.loads(text["content"])
        for style in content["styles"]:
            style["font"]["path"] = ""
        text["content"] = json.dumps(content, ensure_ascii=False)
    meta.update(draft_root_path="", draft_fold_path="", tm_draft_create=0, tm_draft_modified=0)
    for group in meta["draft_materials"]:
        for item in group["value"]:
            item["file_Path"] = "media/" + Path(item["file_Path"]).name
            item.update(import_time=0, import_time_ms=0, create_time=0)
    # Normalize the builder's random identifiers without changing references.
    ids = {}

    def stable(match):
        key = match[0].lower()
        if key not in ids:
            ids[key] = str(uuid.UUID(int=len(ids) + 1, version=4)).upper()
        return ids[key] if "-" in key else ids[key].replace("-", "").lower()

    OUT.mkdir(parents=True, exist_ok=True)
    for obj, name in [(doc, mate.MAIN), (meta, mate.META)]:
        data = json.dumps(obj, indent=2, ensure_ascii=False)
        data = re.sub(r"(?i)[0-9a-f]{8}(?:-?[0-9a-f]{4}){3}-?[0-9a-f]{12}", stable, data)
        if re.search(r"(?i)\"[a-z]:|https?://|\\\\", data):
            raise ValueError("Non-portable project field")
        (OUT / name).write_text(data + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    build()
