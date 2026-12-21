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

def caption(a,text):
    require(a.get("type") in ("text","subtitle") and text and isinstance(text,str),"Expected a simple caption")
    data=json.loads(a["content"])
    styles=data["styles"]
    require(len(styles)==1 and styles[0].get("range")==[0,len(data["text"])],"Multiple or nonstandard text runs. Review manually.")
    require(not any(a.get(x) for x in ("words","current_words","base_content")),"Timed words or alternative text require dedicated editing")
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
    animations = doc["materials"].get("material_animations", [])
    require(not any(entry["id"] in refs for entry in animations), "Existing animation")
    rid = "6763470111253729803"
    root = Path(os.environ["LOCALAPPDATA"]) / "JianyingPro/User Data/Cache/lyra-cli/material-cache/anim_text"
    folders = [p for p in (root / rid / rid).glob("*")
               if (p / "config.json").is_file() and (p / "anim.prefab").is_file()]
    require(len(folders) == 1, "Need a single cached native slide up text preset")
    anim = dict(id=rid, type="in", duration=ms * 1000, path=str(folders[0]),
                resource_id=rid, source_platform=1, name="向上滑动",
                category_id="2066", material_type="1")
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
            require(track["type"]=="text" and "frames" in op and not s.get("extra_material_refs") and not s.get("common_keyframes") and not s.get("keyframe_refs"),"Use a simple text template")
            s=copy.deepcopy(original)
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
            require(math.isfinite(op["gain"]) and 0<=op["gain"]<=10,"Gain out of range")
            s["volume"]=float(op["gain"])
        changes.append(dict(op=action,segment=s["id"],old=old,new=label(a),before_us=before,after_us=bounds(s)))
    for t in d["tracks"]:
        entries=t.get("segments",[])
        if not any(s["id"] in timing for s in entries):continue
        entries.sort(key=lambda s:bounds(s)[0])
        for prev,cur in zip(entries,entries[1:]):
            if {prev["id"],cur["id"]}&timing:
                require(bounds(prev)[1]<=bounds(cur)[0]+1,"Overlapping segments on the same track")
    return changes
