"""Build new plain JSON drafts with the optional local capcut-mate runtime."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import uuid

import mate_setup

try:
    ROOT = mate_setup.verify(mate_setup.home())
except Exception as exc:
    if __name__ == "__main__":
        sys.exit(str(exc))
    raise

sys.path.insert(0, str(ROOT))
import matejy as jy
from text_effect_map_generated import TEXT_EFFECT_MAP

MAIN, META = "draft_content.json", "draft_meta_info.json"
ENUMS = dict(intro=jy.TextIntro, outro=jy.TextOutro, loop=jy.TextLoopAnim,
             filter=jy.FilterType, transition=jy.TransitionType, effect=jy.VideoSceneEffectType,
             character=jy.VideoCharacterEffectType, mask=jy.MaskType, font=jy.FontType)
FILES = mate_setup.INDEXES


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def read_json(path):
    return json.loads(read(path))


def local_path(value):
    p = Path(value)
    if not p.is_absolute() or str(p).startswith("\\\\"):
        raise ValueError("需要本机绝对路径")
    absolute = p.resolve()
    if str(absolute).startswith("\\\\"):
        raise ValueError("需要本机路径")
    return absolute


def catalog(kind):
    if kind in ENUMS:
        for name, entry in ENUMS[kind].__members__.items():
            yield name, getattr(entry.value, "is_vip", None), getattr(entry.value, "resource_id", None)
    elif kind == "flower":
        for name, row in TEXT_EFFECT_MAP.items():
            yield name, row.get("is_vip"), row["effect_id"]
    elif kind in FILES:
        for row in read_json(ROOT / (kind + ".json")):
            yield row["title"], row.get("is_vip"), row.get("sticker_id", row.get("id"))
    else:
        raise ValueError(f"未知资源类别 {kind}")


def resource(kind, name):
    for item, vip, rid in catalog(kind):
        if item == name and vip is False:
            return ENUMS[kind][item] if kind in ENUMS else rid
    raise ValueError(f"{kind}/{name} 不存在或未标明非会员")


def us(t):
    return round(float(t) * 1_000_000)


def caption(row):
    text = row["text"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("字幕不能为空")
    seg = jy.TextSegment(text, jy.Timerange(us(row["start"]), us(row["duration"])),
                         style=jy.TextStyle(size=row.get("size", 8), bold=True),
                         clip_settings=jy.ClipSettings(transform_y=row.get("y", -0.65)))
    if row.get("highlight"):
        if row.get("flower"):
            raise ValueError("同一字幕不能同时用花字和高亮")
        spans = list(re.finditer(re.escape(row["highlight"]), text))
        if not spans:
            raise ValueError("高亮词不存在")
        cuts = sorted({0, len(text), *(p for match in spans for p in match.span())})
        seg.use_extra_styles_only = True
        for a, b in zip(cuts, cuts[1:]):
            color = [1, .76, .15] if text[a:b] == row["highlight"] else [1, 1, 1]
            positions = [len(text[:i].encode("utf-16-le")) // 2 for i in (a, b)]
            seg.extra_styles.append(dict(range=positions, size=seg.style.size, bold=True,
                                         fill=dict(content=dict(solid=dict(color=color)))))
    if row.get("flower"):
        seg.add_effect(resource("flower", row["flower"]))
    for key in ("intro", "outro", "loop"):
        if row.get(key):
            seg.add_animation(resource(key, row[key]))
    return seg


def rectangle(template):
    location = template or os.getenv("JY_MATE_MASK_TEMPLATE")
    default = Path(os.environ["LOCALAPPDATA"]) / "JianyingLocalEdit" / "rectangle.json"
    if not location and default.is_file():
        location = default
    if not location:
        raise ValueError("动态矩形需配置本机 mask_template 或 JY_MATE_MASK_TEMPLATE，见 references/mate.md")
    obj = read_json(local_path(location))
    if isinstance(obj, dict) and isinstance(obj.get("materials"), dict):
        # A user-selected, plaintext test draft may supply one unambiguous rectangle.
        masks = [m for m in obj["materials"].get("common_mask", [])
                 if isinstance(m, dict) and m.get("resource_type") == "rectangle"]
        if len(masks) != 1:
            raise ValueError("测试草稿需包含一个矩形蒙版，请单独指定一个矩形模板文件")
        obj = masks[0]
    if (not isinstance(obj, dict) or obj.get("type") != "mask" or obj.get("resource_type") != "rectangle"
            or not obj.get("resource_id") or not obj.get("path")):
        raise ValueError("矩形模板需为本机的单个 rectangle 蒙版对象，并包含 resource_id 和 path")
    if not local_path(obj["path"]).is_dir():
        raise FileNotFoundError("本机矩形蒙版资源目录不存在，请先在剪映加载后更新模板")
    allowed = ("type", "category", "category_name", "category_id", "resource_id",
               "name", "resource_type", "path", "text_config")
    return {key: obj[key] for key in allowed if key in obj}


def adapt121(doc, template=None):
    """Bind native 12.1 rectangle keyframes to an instance of a user-supplied mask."""
    mats = doc["materials"]
    names = dict(PostionX="PositionX", PostionY="PositionY", SizeX="SizeWidth",
                 SizeY="SizeHeight", Rotation="Rotation", Feather="Feather")
    for mask in list(mats.get("masks", [])):
        if mask["resource_type"] != "rectangle":
            raise ValueError("目前只支持矩形蒙版")
        native = rectangle(template)
        cid = str(uuid.uuid4()).upper()
        native.update(id=mask["id"], constant_material_id=cid, config=mask["config"])
        for track in doc["tracks"]:
            for seg in track["segments"]:
                if mask["id"] not in seg.get("extra_material_refs", []):
                    continue
                for key in seg.get("common_keyframes", []):
                    prop = key["property_type"]
                    if prop.startswith("KFTypeMask"):
                        key.update(material_id=cid, property_type="KFTypeCommonMask" + names[prop[10:]])
        mats.setdefault("common_mask", []).append(native)
        mats["masks"].remove(mask)


def media_segment(row, kind, start, duration):
    path = local_path(row["path"])
    if not path.is_file():
        raise FileNotFoundError(f"找不到素材 {path}")
    source_start = us(row.get("in", 0))
    if source_start < 0:
        raise ValueError("素材入点不能为负数")
    cls = jy.VideoSegment if kind == "video" else jy.AudioSegment
    seg = cls(str(path), jy.Timerange(start, duration),
              source_timerange=jy.Timerange(source_start, duration), volume=row.get("volume", 1))
    if "mask" in row:
        mask = dict(row["mask"])
        keys = mask.pop("keys", [])
        if mask.pop("type") != "矩形":
            raise ValueError("目前只支持矩形蒙版")
        seg.add_mask(jy.MaskType["矩形"], **mask)
        for frame in keys:
            params = dict(frame)
            t = us(params.pop("t"))
            if not 0 <= t <= duration:
                raise ValueError("蒙版关键帧超出片段")
            seg.add_mask_keyframe(t, **params)
    for key in ("filter", "effect", "transition"):
        if key in row:
            getattr(seg, "add_" + key)(resource(key, row[key]))
    return seg


def metadata(doc, dest):
    now = time.time_ns() // 1000
    meta = read_json(ROOT / "matejy/assets/draft_meta_info.json")
    pool = []
    for group, typ in (("videos", "video"), ("audios", "music")):
        for item in doc["materials"][group]:
            path = Path(item["path"])
            item.update(local_material_id=str(uuid.uuid4()), path=path.as_posix())
            pool.append(dict(id=item["local_material_id"], file_Path=item["path"], extra_info=path.name,
                             duration=item["duration"], metetype="photo" if item.get("type") == "photo" else typ,
                             width=item.get("width", 0), height=item.get("height", 0), type=0, item_source=1, md5="",
                             import_time=now // 1000000, import_time_ms=now + len(pool),
                             create_time=int(path.stat().st_mtime),
                             roughcut_time_range=dict(start=0, duration=item["duration"]),
                             sub_time_range=dict(start=-1, duration=-1)))
    meta.update(draft_name=dest.name, draft_id=doc["id"], draft_root_path=dest.parent.as_posix(),
                draft_fold_path=dest.as_posix(), draft_new_version=doc["new_version"], tm_duration=doc["duration"],
                tm_draft_create=now, tm_draft_modified=now, draft_cover="",
                draft_timeline_materials_size_=sum(Path(i["file_Path"]).stat().st_size for i in pool))
    meta["draft_materials"][0]["value"] = pool
    return meta


def build(plan, dest):
    if sys.platform != "win32":
        raise OSError("仅支持 Windows")
    dest = local_path(dest)
    if dest.exists():
        raise FileExistsError(f"同名目标已存在，禁止覆盖 {dest}")
    if not plan["clips"]:
        raise ValueError("需要视频或图片")
    if any(type(n) is not int or n <= 0 for n in (plan["width"], plan["height"], plan.get("fps", 30))):
        raise ValueError("画布宽高和帧率需要正整数")
    script = jy.ScriptFile(plan["width"], plan["height"], plan.get("fps", 30), True)
    tracks = {}
    for kind, rows in (("video", plan["clips"]), ("audio", plan.get("audio", [])),
                       ("text", plan.get("captions", []))):
        for row in rows:
            name = row.get("track", kind)
            if name not in tracks:
                script.add_track(getattr(jy.TrackType, kind), name, relative_index=len(tracks))
                tracks[name] = kind
            if tracks[name] != kind:
                raise ValueError("不同类型的轨道名称不能重复")
            start, duration = us(row["start"]), us(row["duration"])
            if start < 0 or duration <= 0:
                raise ValueError("时间范围错误")
            seg = caption(row) if kind == "text" else media_segment(row, kind, start, duration)
            script.add_segment(seg, name)
    doc = json.loads(script.dumps())
    adapt121(doc, plan.get("mask_template"))
    doc.update(id=str(uuid.uuid4()).upper(), name=dest.name)
    meta = metadata(doc, dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".mate-build-") as tmp:
        stage = Path(tmp) / "draft"
        stage.mkdir()
        for filename, data in ((MAIN, doc), (META, meta)):
            (stage / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
                                          encoding="utf-8")
        timeline = read_json(stage / MAIN)
        if not timeline["tracks"] or timeline["id"] != read_json(stage / META)["draft_id"]:
            raise ValueError("工程回读失败")
        stage.rename(dest)  # Windows refuses existing targets, including an empty directory.
    return dict(draft=str(dest), duration=doc["duration"] / 1e6, tracks=len(tracks),
                media=len(meta["draft_materials"][0]["value"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    search = sub.add_parser("search")
    search.add_argument("kind", choices=[*ENUMS, *FILES, "flower"])
    search.add_argument("word", nargs="?", default="")
    search.add_argument("--free", action="store_true")
    create = sub.add_parser("build")
    create.add_argument("plan", type=Path)
    create.add_argument("dest", type=Path)
    sub.add_parser("doctor")
    args = parser.parse_args()
    if args.cmd == "search":
        items = [dict(name=n, vip=v, id=i) for n, v, i in catalog(args.kind)
                 if args.word in n and (not args.free or v is False)]
        result = dict(total=len(items), items=items[:40])
    elif args.cmd == "doctor":
        result = dict(commit=mate_setup.COMMIT,
                      catalogs={k: sum(1 for _ in catalog(k)) for k in [*ENUMS, *FILES, "flower"]})
        if (os.getenv("JY_MATE_MASK_TEMPLATE") or
                (Path(os.environ["LOCALAPPDATA"]) / "JianyingLocalEdit" / "rectangle.json").is_file()):
            rectangle(None)
            result["rectangle"] = "configured"
    else:
        result = build(read_json(args.plan), args.dest)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"{type(exc).__name__}: {exc}")
