"""Practice on a new copy of the bundled example. There is no --draft option."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import uuid

from draft import MAIN, META, Draft, digest, normal, read, require, snapshot, write
from edits import apply_plan
import jy

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
MEDIA = ("orbit.mp4", "pulse.wav", "tide.mp4", "drop.wav")
ROLES = {"shot": ("video", 0), "sfx": ("audio", 0), "intro": ("text", 0), "outro": ("text", 1)}


def cases():
    return {row["id"]: row for row in read(DEMO / "cases.json")}


def needs_probe(row):
    return any(edit["op"] == "replace" for edit in row["edits"])


def fresh(work):
    work = work.absolute()
    require(not str(work).startswith("\\\\"), "Use a new local directory.")
    require(not work.exists() and not work.is_symlink(), "Use a new --work directory / 请换全新目录")
    work = work.resolve()
    require(not work.is_relative_to(ROOT) and not str(work).startswith("\\\\"),
            "Keep --work on local disk outside the skill / 请在技能目录外练习")
    work.mkdir(parents=True, exist_ok=False)
    return work


def materialize(work):
    folder = work / "copy"
    folder.mkdir()
    media = work / "media"
    media.mkdir()
    for name in MEDIA:
        path = DEMO / "media" / name
        normal(path)
        shutil.copyfile(path, media / name)

    doc, meta = (read(DEMO / "project" / name) for name in (MAIN, META))
    project = str(uuid.uuid4()).upper()
    doc.update(id=project, name="Orbit-" + project[:8])
    meta.update(draft_id=project, draft_name=doc["name"], draft_root_path=work.as_posix(),
                draft_fold_path=folder.as_posix())

    def bind(value):
        require(value in ("media/orbit.mp4", "media/pulse.wav"), "Unexpected sample path")
        return (work / value).as_posix()

    for kind in ("videos", "audios"):
        for item in doc["materials"][kind]:
            item["path"] = bind(item["path"])
    for group in meta["draft_materials"]:
        for item in group["value"]:
            item["file_Path"] = bind(item["file_Path"])
    write(folder / MAIN, doc)
    write(folder / META, meta)
    return folder


def plan_for(work, row, doc):
    tracks = {t["type"]: t["segments"] for t in doc["tracks"]}
    edits = []
    for step in row["edits"]:
        kind, index = ROLES[step["segment"]]
        edit = dict(step, segment=tracks[kind][index]["id"])
        if step["op"] == "replace":
            require(step["path"] in MEDIA, "Unknown demo asset")
            edit["path"] = (work / "media" / step["path"]).as_posix()
        edits.append(edit)
    return {"fps": doc["fps"], "edits": edits}


def summary(row, result):
    def time(pair):
        return "–".join(f"{t / 1e6:.3f}" for t in pair) + "s"

    lines = [f'{row["id"]}  {row["zh"]} / {row["en"]}', ""]
    for edit in result["edits"]:
        start = time(edit["before_us"])
        end = time(edit["after_us"])
        label = lambda key: json.dumps(edit[key], ensure_ascii=False)
        if edit["op"] == "insert_subtitle":
            detail = f'+ {label("new")}  {end}'
        elif edit["op"] == "volume":
            detail = f'{label("old")}  {edit["before_gain"]} → {edit["after_gain"]}'
        else:
            detail = f'{label("old")}  {start} → {label("new")}  {end}'
        if "source_us" in edit:
            offset, length = edit["source_us"]
            detail += f"  [source {time([offset, offset + length])}]"
        lines.append(f'{edit["op"]:<16}{detail}')
    return "\n".join(lines + ["", row["check"], "", "review = " + result["review"]]) + "\n"


def preview(work, row):
    if needs_probe(row):
        require(shutil.which("ffprobe"), "Missing ffprobe / 替换媒体需 ffprobe，可先试 01–12 或 19")
    work = fresh(work)
    folder = materialize(work)
    job = work / "job"
    draft = Draft(folder)
    before = snapshot(folder)
    plan = plan_for(work, row, draft.doc)
    write(work / "plan.json", plan)
    jy.prepare(folder, job)
    result = jy.stage(folder, job, lambda base: apply_plan(base, plan))
    require(not result["diff"]["unresolved_paths"], "Missing demo media")
    require(snapshot(folder) == before, "Preview changed the sample")
    write(work / "demo.json", {"case": row["id"], "project": draft.project,
                               "review": result["review"], "before": before})
    (work / "preview.txt").write_text(summary(row, result), encoding="utf-8-sig")
    return dict(case=row["id"], preview_unchanged=True, **result)


def publish(work, token, restore=False):
    for path in (work, work / "copy", work / "job", work / "demo.json"):
        normal(path)
    work = work.resolve(strict=True)
    info = read(work / "demo.json")
    folder, job = work / "copy", work / "job"
    require(info["review"] == token, "Wrong review / 校验值与本次预览不符")
    base = read(job / "base.json")
    require(base["project"] == info["project"] and base["before"] == info["before"]
            and set(base["before"]) == {MAIN, META}, "Demo job mismatch")
    review = read(job / "review.json")
    require(digest(review) == token, "Review changed")
    result = jy.commit(folder, job, token, restore=restore)
    expected = info["before"].copy()
    if not restore:
        expected.update(review["patch"])
    require(snapshot(folder) == expected, "Demo files do not match expected bytes")
    return {"case": info["case"], "mode": "restore" if restore else "apply",
            "verified": True, "changed": result.get("changed", []),
            "byte_identical": restore, "tracks": Draft(folder).info(start=0)["tracks"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("list")
    rows = cases()
    for name in ("preview", "run", "apply", "restore"):
        sub = commands.add_parser(name)
        if name in ("preview", "run"):
            sub.add_argument("case", choices=rows)
        else:
            sub.add_argument("--review", required=True)
        sub.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    if args.cmd == "list":
        for key, row in rows.items():
            suffix = "  [ffprobe]" if needs_probe(row) else ""
            print(f'{key}  {row["zh"]} / {row["en"]}{suffix}')
        return
    args.work = args.work.expanduser()
    if args.cmd in ("preview", "run"):
        result = preview(args.work, rows[args.case])
        if args.cmd == "run":
            applied = publish(args.work, result["review"])
            restored = publish(args.work, result["review"], restore=True)
            result.update(applied=applied["verified"], restored=restored["verified"],
                          byte_identical=restored["byte_identical"])
    else:
        result = publish(args.work, args.review, restore=args.cmd == "restore")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"{type(error).__name__}: {error}")
