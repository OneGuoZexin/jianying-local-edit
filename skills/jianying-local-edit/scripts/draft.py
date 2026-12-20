"""Local Jianying draft I/O. Never point sub-processes at a live draft for writing."""
from runtime import verify, require, sha
from pathlib import Path
from formatlib.draft_codec import JianyingDraftCryptoCodec, DraftCryptoConfig
import copy, json, hashlib, os, stat
from functools import lru_cache

MAIN="draft_content.json"
META="draft_meta_info.json"
AGENCY="draft_agency_info.json"
IDS="common_attachment/attachment_id_mapping.json"
LOCK=".locked"

def compact(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()

def read(p):
    return json.loads(p.read_text("utf-8-sig"))

def write(p,value):
    with p.open("x",encoding="utf-8") as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)

def normal(p):
    require(not (p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT), "Linked path: "+str(p))

def snapshot(folder, skip_lock=False):
    normal(folder)
    files={}
    def fail(exc):
        raise exc
    for base,dirs,names in os.walk(folder,onerror=fail):
        for name in dirs+names:
            p=Path(base)/name
            rel=p.relative_to(folder).as_posix()
            if skip_lock and rel==LOCK: continue
            normal(p)
            if name in names: files[rel]=sha(p)
    return files

@lru_cache()
def codec():
    return JianyingDraftCryptoCodec(DraftCryptoConfig(jy_install_dir=verify(),isolated=True,timeout=45))

def decode(raw):
    try:
        obj=json.loads(raw.decode("utf-8-sig"))
        fmt="utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    except (UnicodeError,ValueError):
        obj=codec().decode(raw)
        fmt="native"
    require(isinstance(obj,dict),"Unsupported top-level object")
    return obj,fmt

def encode(obj,fmt):
    data=compact(obj)
    raw=codec().encode(data) if fmt=="native" else data.encode(fmt)
    check,detected=decode(raw)
    require(detected==fmt and digest(check)==digest(obj),"Non-reversible encoding")
    return raw

def material_map(doc):
    items=[a for coll in doc["materials"].values() if isinstance(coll,list) for a in coll
           if isinstance(a,dict) and a.get("id")]
    result={m["id"]:m for m in items}
    require(len(items)==len(result),"Duplicate material IDs")
    return result

def allsegments(doc):
    return [s for t in doc["tracks"] for s in t.get("segments",[])]

def lookup(doc):
    segments=allsegments(doc)
    result={s["id"]:s for s in segments}
    require(len(result)==len(segments),"Duplicate segment IDs")
    return result

def label(m):
    if m.get("path"):return Path(m["path"]).name
    if m.get("content"):
        try:return json.loads(m["content"])["text"]
        except (ValueError,KeyError,TypeError):pass
    return m.get("name",m.get("type",""))

def bounds(s):
    r=s["target_timerange"]
    a=r.get("start",0)
    return a,a+r["duration"]

class Draft:
    def __init__(self,folder):
        self.folder=folder
        self.docs={}
        self.formats={}
        self.groups={}
        self.original={}
        self.assets={}
        self.doc=self.open_doc(MAIN,[MAIN])
        d=self.doc
        require(d.get("id") and isinstance(d.get("tracks"),list) and "materials" in d, "Not a timeline")
        self.mirrors=[MAIN]
        layout=folder/"timeline_layout.json"
        sub=folder/"Timelines"
        prefixes=[""]
        if layout.is_file() or sub.exists():
            active=read(layout)["activeTimeline"] if layout.is_file() else d["id"]
            require(active==d["id"] and Path(active).name==active and active not in (".",".."),"Ambiguous active timeline")
            prefix="Timelines/"+active+"/"
            require((folder/prefix/MAIN).is_file(),"Missing active timeline")
            prefixes.append(prefix)
            self.mirrors.append(prefix+MAIN)
        for prefix in prefixes:
            rel=prefix+"template-2.tmp"
            if (folder/rel).is_file(): self.mirrors.append(rel)
        require(all(sha(folder/f)==sha(folder/MAIN) for f in self.mirrors),"Active timeline copies differ. Do not overwrite.")
        self.groups[MAIN]=self.mirrors
        self.meta=self.open_doc(META,[META]) if (folder/META).is_file() else {}
        maps=[p+IDS for p in prefixes if (folder/(p+IDS)).is_file()]
        self.mapping=self.open_doc(IDS,maps) if maps else None
        self.agency=self.open_doc(AGENCY,[AGENCY]) if (folder/AGENCY).is_file() and (folder/AGENCY).stat().st_size else {}
        self.timeline=d["id"]
        self.project=self.meta.get("draft_id")
        self.allowed={MAIN,META,IDS,AGENCY}
    def open_doc(self,k,group):
        obj,fmt=decode((self.folder/group[0]).read_bytes())
        for rel in group[1:]:
            check,other=decode((self.folder/rel).read_bytes())
            require(digest(check)==digest(obj) and other==fmt, "Divergent companions: "+rel)
        self.docs[k]=obj
        self.groups[k]=group
        self.formats[k]=fmt
        self.original[k]=copy.deepcopy(obj)
        return obj
    def info(self,start=None,end=None):
        d=self.doc
        m=material_map(d)
        meta=dict(draft_id=self.project,timeline_id=self.timeline,duration_us=d.get("duration"),
                  fps=d.get("fps"),canvas=d.get("canvas_config"),format=self.formats[MAIN],
                  copies=self.mirrors,tracks=[])
        for i,t in enumerate(d["tracks"]):
            tr=dict(index=i,name=t.get("name",""),kind=t["type"],count=len(t.get("segments",[])))
            meta["tracks"].append(tr)
            if start is None and end is None:continue
            tr["segments"]=[]
            for s in t.get("segments",[]):
                a,b=bounds(s)
                if (start is not None and b<=start*1e6) or (end is not None and a>=end*1e6):continue
                asset=m.get(s.get("material_id"),{})
                tr["segments"].append(dict(id=s["id"],seconds=[a/1e6,b/1e6],value=label(asset),
                                           source=s.get("source_timerange"),volume=s.get("volume",1.0)))
        return meta
    def validate(self):
        d=self.doc
        require(self.project and self.project==self.meta.get("draft_id") and self.timeline==d["id"],"Draft or timeline ID missing or changed")
        before=self.original[MAIN]
        segments=lookup(d)
        materials=material_map(d)
        previous=lookup(before)
        oldmat=material_map(before)
        require(isinstance(d.get("duration"),int) and d["duration"]>0,"Invalid duration")
        fps=d.get('fps') or 30
        for key,s in segments.items():
            mid=s["material_id"]
            require(mid in materials,"Missing segment material: "+key)
            for ref in s.get("extra_material_refs",[]):
                require(ref in materials,"Dangling extra reference: "+key)
            mat=materials[mid]
            if s==previous.get(key) and mat==oldmat.get(mid):continue
            a,b=bounds(s)
            require(0<=a<b<=d["duration"]+1,"Out of timeline: "+key)
            if mat.get("path"):
                p=Path(mat["path"])
                require(p.is_absolute() and p.is_file(),"Missing changed media: "+str(p))
                self.assets[p.as_posix()]=sha(p)
            if s.get("source_timerange") and mat.get("duration"):
                r=s["source_timerange"]
                require(r.get("start",0)>=0 and r["duration"]>0 and r.get("start",0)+r["duration"]<=mat["duration"]+1,
                        "Source exceeds material duration")
        if self.mapping is not None:
            mp=self.mapping["id_mapping"]
            pairs=mp["mapping"]
            uuids={q["uuid"] for q in pairs}
            short={int(q["short_id"]) for q in pairs}
            require(len(uuids)==len(pairs)==len(short) and int(mp["next_index"])>max(short,default=-1),"Invalid ID map")
            require(set(segments)-uuids<=set(previous)-{v["uuid"] for v in self.original[IDS]["id_mapping"]["mapping"]},"Missing new segment ID")
        return True
    def stage_files(self,out):
        self.validate()
        changed=[k for k,v in self.docs.items() if digest(v)!=digest(self.original[k])]
        require(MAIN in changed,"No timeline edits")
        for k in changed:
            data=encode(self.docs[k],self.formats[k])
            for rel in self.groups[k]:
                p=out/rel
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:f.write(data)
                require(sha(p)==hashlib.sha256(data).hexdigest(),"Staged file mismatch")
        return changed
