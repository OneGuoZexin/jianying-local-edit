"""Small, ID-bound operations on an in-memory Draft. No live file writes."""
from draft import compact,lookup,allsegments,bounds,material_map,label,require,Path
from fractions import Fraction
import copy, json, math, os, subprocess, uuid

def new_id():
    return str(uuid.uuid4()).upper()

def microseconds(plan,doc,pair):
    rate=plan.get("fps",doc.get("fps"))
    require(rate,"Specify the verified FPS when the draft omits fps")
    rate=Fraction(str(rate))
    require(0<rate<=240 and (not doc.get("fps") or abs(float(rate)-doc["fps"])<.001),"Wrong FPS")
    require(len(pair)==2 and all(type(z)==int for z in pair) and 0<=pair[0]<pair[1],"Use half-open frame ranges")
    start,end=[int(f*1000000/rate) for f in pair]
    return dict(start=start,duration=end-start)

def empty_words(value):
    # capcut-mate emits all three empty arrays even for plain captions.
    return value in (None, "", [], {}, {"start_time": [], "end_time": [], "text": []})

def empty_animation(ref):
    return dict(id=ref, type="sticker_animation", multi_language_current="none", animations=[])

def clone_caption_refs(doc, segment):
    refs = segment.get("extra_material_refs")
    if not refs:
        return
    # Only accept the exact empty animation emitted on plain mate captions.
    # Never share the original animation material with the new segment.
    require(isinstance(refs, list) and len(refs) == 1 and isinstance(refs[0], str)
            and refs[0], "Use a simple text template")
    animations = doc["materials"].get("material_animations", [])
    require(empty_animation(refs[0]) in animations, "Use a simple text template")
    empty = empty_animation(new_id())
    animations.append(empty)
    segment["extra_material_refs"] = [empty["id"]]

def caption(a,text):
    require(a.get("type") in ("text","subtitle") and text and isinstance(text,str),"Expected a simple caption")
    data=json.loads(a["content"])
    styles=data["styles"]
    require(len(styles)==1 and styles[0].get("range")==[0,len(data["text"])],"Multiple or nonstandard text runs. Review manually.")
    require(empty_words(a.get("words")) and empty_words(a.get("current_words"))
            and not a.get("base_content"), "Timed words or alternative text require dedicated editing")
    require(all(ord(ch)<=65535 for ch in text),"Review UTF-16 positions for emoji")
    data["text"]=text
    styles[0]["range"]=[0,len(text)]
    a["content"]=compact(data)
    if "translate_original_text" in a:a["translate_original_text"]=text

def probe(p,kind):
    r=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(p)],
                     check=True,capture_output=True,timeout=90)
    info=json.loads(r.stdout)
    streams=[x for x in info["streams"] if x["codec_type"]==kind]
    require(len(streams)==1,"Expected a single "+kind+" stream")
    stream=streams[0]
    duration=int(Fraction(str(stream.get("duration") or info['format']['duration']))*1000000)
    if stream.get('duration_ts') and stream.get('time_base'):
        duration=int(stream['duration_ts']*Fraction(stream['time_base'])*1000000)
    require(duration>0,"No media duration")
    return stream,duration

def replace(draft,a,s,op,rate):
    path=Path(op["path"])
    require(path.is_absolute() and path.is_file(),"Supply a permanent absolute media path")
    p=path.resolve()
    require(not p.is_relative_to(draft.folder) and p!=Path(a["path"]).resolve(),"Keep a distinct file for the new media")
    old=a["path"]
    kind={"video":"video","music":"audio","audio":"audio"}.get(a["type"])
    # mate marks imported local WAVs as extract_music. Retain the original material type.
    if a["type"]=="extract_music" and Path(old).suffix.lower()==".wav":
        kind="audio"
    require(kind and p.suffix.lower()==Path(old).suffix.lower(),"Match original stream type and container")
    siblings=list(material_map(draft.doc).values())
    require(sum(m.get("local_material_id")==a.get("local_material_id") for m in siblings)==1,"Shared local ID")
    require(sum(Path(m['path'])==Path(old) for m in siblings if m.get("path"))==1,"Shared source path")
    local=[item for group in draft.meta["draft_materials"] for item in group["value"]
           if isinstance(item,dict) and item.get("id")==a.get("local_material_id")]
    require(len(local)==1 and Path(local[0]["file_Path"])==Path(old),"Material library mismatch")
    item=local[0]
    stream,dur=probe(p,kind)
    prior,_=probe(Path(old),kind)
    if kind=="video":
        require((stream["width"],stream["height"])==(a["width"],a["height"]),"Match dimensions or reconcile transforms first")
        require(stream.get('pix_fmt')==prior.get('pix_fmt'),"Pixel format changed. Check alpha and colors.")
    else:
        require((stream.get("sample_rate"),stream.get("channels"))==(prior.get("sample_rate"),prior.get("channels")),"Audio format changed")
    require(s.get("speed",1)==1 and not s.get("is_reverse"),"Review speed and reverse before trimming")
    first,length=op.get("source_us",[0,dur])
    require(type(first)==type(length)==int and 0<=first<first+length<=dur,"Invalid source_us")
    require(abs(length-s["target_timerange"]["duration"])<=1+500000/float(rate),"Source and target differ by more than half a frame")
    s["source_timerange"]={"duration":length}
    if first:s["source_timerange"]["start"]=first
    for data in draft.agency.get("marterial",[]):
        if data.get("source_path") and Path(data["source_path"])==Path(old):data["source_path"]=p.as_posix()
    a.update(path=p.as_posix(),duration=dur)
    a["material_name" if kind=="video" else "name"]=p.name
    item.update(extra_info=p.name,file_Path=a["path"],duration=dur,md5="")
    item["roughcut_time_range"]=dict(start=0,duration=dur)
    if draft.meta.get("draft_timeline_materials_size_",0)>0:
        draft.meta["draft_timeline_materials_size_"]+=p.stat().st_size-Path(old).stat().st_size

def slide_up(doc, segment, ms):
    """Attach the native cached preset without rewriting existing motion."""
    duration = segment["target_timerange"]["duration"]
    require(type(ms) is int and 0 < ms * 1000 < duration, "Invalid entrance length")
    require(not segment.get("common_keyframes") and not segment.get("keyframe_refs"),
            "Existing keyframes")
    refs = segment.get("extra_material_refs", [])
    require(isinstance(refs, list) and all(isinstance(r, str) and r for r in refs),
            "Invalid animation references")
    animations = doc["materials"].get("material_animations", [])
    attached = [entry for entry in animations if entry["id"] in refs]
    if attached:
        # Only fill the one empty, private slot generated for a plain caption.
        require(len(refs) == 1 and attached == [empty_animation(refs[0])], "Existing animation")
        require(sum(refs[0] in (s.get("extra_material_refs") or []) for s in allsegments(doc)) == 1,
                "Shared animation")
    rid = "6763470111253729803"
    root = Path(os.environ["LOCALAPPDATA"]) / "JianyingPro/User Data/Cache/lyra-cli/material-cache/anim_text"
    folders = [p for p in (root / rid / rid).glob("*")
               if (p / "config.json").is_file() and (p / "anim.prefab").is_file()]
    require(len(folders) == 1, "Need a single cached native slide up text preset")
    anim = dict(id=rid, type="in", duration=ms * 1000, path=str(folders[0]),
                resource_id=rid, source_platform=1, name="向上滑动",
                category_id="2066", material_type="1")
    if attached:
        attached[0]["animations"].append(anim)
        return
    ref = new_id()
    doc["materials"].setdefault("material_animations", []).append(
        dict(id=ref, type="sticker_animation", animations=[anim]))
    segment.setdefault("extra_material_refs", []).append(ref)


def apply_plan(draft,plan):
    require(set(plan)<={"fps","edits"} and plan["edits"],"Empty or unknown plan")
    d=draft.doc
    segments=lookup(d)
    materials=material_map(d)
    track_of={s["id"]:tr for tr in d["tracks"] for s in tr.get("segments",[])}
    timing=set()
    changes=[]
    allowed={"subtitle":{"text","frames","rise_ms"},"insert_subtitle":{"text","frames"},
             "replace":{"path","frames","source_us"},"volume":{"gain"},"timing":{"frames"}}
    for op in plan["edits"]:
        action=op["op"]
        require(action in allowed and set(op)<={"op","segment","old"}|allowed[action],"Invalid edit fields")
        original=segments[op["segment"]]
        track=track_of[op["segment"]]
        s=original
        a=materials[s["material_id"]]
        old=label(a)
        require(old==op["old"],"Unexpected old value for "+s["id"])
        if action in ("replace","subtitle"):
            require(sum(z["material_id"]==a["id"] for z in allsegments(d))==1,"Duplicate material first")
        if action=="insert_subtitle":
            require(track["type"]=="text" and "frames" in op and not s.get("common_keyframes") and not s.get("keyframe_refs"),"Use a simple text template")
            s=copy.deepcopy(original)
            clone_caption_refs(d, s)
            a=copy.deepcopy(a)
            s["id"]=new_id()
            a["id"]=s["material_id"]=new_id()
            for font in a.get("fonts",[]):font["id"]=new_id()
            s["render_index"]=max(z.get("render_index",0) for z in track["segments"])+1
            d["materials"]["texts"].append(a)
            track["segments"].append(s)
            if draft.mapping is not None:
                mp=draft.mapping["id_mapping"]
                mp["mapping"].append(dict(short_id=str(mp["next_index"]),uuid=s["id"]))
                mp["next_index"]+=1
        before=bounds(s)
        if "frames" in op:
            s["target_timerange"]=microseconds(plan,d,op["frames"])
            timing.add(s["id"])
        if action=="timing":
            require("frames" in op and (track["type"]=="text" or before[1]-before[0]==s["target_timerange"]["duration"] or abs(before[1]-before[0]-s["target_timerange"]["duration"])==1),"Only move AV segments. Use replace for retrimming.")
        if action in ("subtitle","insert_subtitle"):
            caption(a,op["text"])
            if "rise_ms" in op:
                require(track["type"] == "text", "Expected a text track")
                slide_up(d, s, op["rise_ms"])
        if action=="replace":
            rate=plan.get("fps") or d.get("fps")
            require(rate,"Verify the FPS for replacements")
            replace(draft,a,s,op,Fraction(str(rate)))
        if action=="volume":
            require(track["type"] in ("audio","video") and not s.get("common_keyframes") and not s.get("keyframe_refs"),"Review keyframed volume separately")
            old_gain = s.get("volume", 1.0)
            require(type(op["gain"]) in (int, float) and math.isfinite(op["gain"]) and 0<=op["gain"]<=10,"Gain out of range")
            s["volume"]=float(op["gain"])
        changes.append(dict(op=action,segment=s["id"],old=old,new=label(a),before_us=before,after_us=bounds(s)))
        if action == "volume":
            changes[-1].update(before_gain=old_gain, after_gain=s["volume"])
        if action == "replace":
            changes[-1].update(source_us=[s["source_timerange"].get("start", 0),
                                           s["source_timerange"]["duration"]])
    for t in d["tracks"]:
        entries=t.get("segments",[])
        if not any(s["id"] in timing for s in entries):continue
        entries.sort(key=lambda s:bounds(s)[0])
        for prev,cur in zip(entries,entries[1:]):
            if {prev["id"],cur["id"]}&timing:
                require(bounds(prev)[1]<=bounds(cur)[0]+1,"Overlapping segments on the same track")
    return changes
