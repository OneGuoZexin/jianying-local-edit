"""CLI for backup, staging, review, checked publication and exact rollback."""
import argparse, contextlib, ctypes, ctypes.wintypes as wt
import json, os, shutil, sys, time, uuid
from draft import (Draft, MAIN, LOCK, Path, compact, digest, encode, normal, read,
                   require, sha, snapshot, write, lookup, material_map)
from edits import apply_plan

def locations(folder,job):
    require(folder.is_absolute() and job.is_absolute(),"Use absolute draft and job paths")
    normal(folder)
    folder=folder.resolve(strict=True)
    job=job.resolve()
    require(folder.is_dir() and (folder/MAIN).is_file(),"Select one draft folder")
    require(not folder.is_relative_to(job) and not job.is_relative_to(folder),"Store jobs outside the draft")
    return folder,job

def prepare(folder,job):
    folder,job=locations(folder,job)
    require(not job.exists(),"Use a new job path")
    before=snapshot(folder)
    job.mkdir(parents=True)
    base=job/"backup"
    shutil.copytree(folder,base)
    require(before==snapshot(base)==snapshot(folder),"Source changed while backing up")
    draft=Draft(base)
    require(draft.project,"Missing local project ID")
    for key,obj in draft.docs.items():
        encode(obj,draft.formats[key])
    record={"folder":str(folder),"project":draft.project,"timeline":draft.timeline,"before":before}
    write(job/"base.json",record)
    return {"backup":str(base),"files":len(before),"roundtrip":True,"summary":draft.info()}

def load_base(folder,job):
    record=read(job/"base.json")
    require(record["folder"]==str(folder),"Wrong job for this draft path")
    base=job/"backup"
    require(snapshot(base)==record["before"],"Backup changed")
    draft=Draft(base)
    require((draft.project,draft.timeline)==(record["project"],record["timeline"]),"Backup identity changed")
    return record,draft

def inspect_changes(draft):
    bef=draft.original[MAIN]
    aft=draft.doc
    def changes(a,b):
        return {"changed":[k for k in a if k in b and a[k]!=b[k]],
                "added":[k for k in b if k not in a],"removed":[k for k in a if k not in b]}
    diff={"segments":changes(lookup(bef),lookup(aft)),"materials":changes(material_map(bef),material_map(aft)),
          "settings":sorted(k for k in set(bef)|set(aft) if k not in ("tracks","materials") and bef.get(k)!=aft.get(k))}
    missing=[]
    for v in material_map(aft).values():
        if v.get("path") and not Path(v["path"]).is_file():missing.append(v["path"])
    diff["unresolved_paths"]=missing
    return diff

def stage(folder,job,editor):
    folder,job=locations(folder,job)
    record,draft=load_base(folder,job)
    require(snapshot(folder)==record["before"],"Draft changed. Start a fresh job.")
    output=job/"staged"
    require(not output.exists() and not (job/"review.json").exists(),"New job needed for a new staged revision")
    changes=editor(draft)
    diff=inspect_changes(draft)
    output.mkdir()
    changed=draft.stage_files(output)
    patch=snapshot(output)
    require(set(patch)<=set(record["before"]) and MAIN in patch,"Unexpected files")
    review={"base":digest(record),"patch":patch,"documents":{k:digest(draft.docs[k]) for k in changed},
            "assets":draft.assets,"edits":changes,"diff":diff}
    write(job/"review.json",review)
    return {"review":digest(review),"edits":changes,"diff":diff,"files":list(patch)}

@contextlib.contextmanager
def exclusive(path):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    create=kernel.CreateFileW
    create.argtypes=[wt.LPCWSTR,wt.DWORD,wt.DWORD,wt.LPVOID,wt.DWORD,wt.DWORD,wt.HANDLE]
    create.restype=wt.HANDLE
    close=kernel.CloseHandle
    close.argtypes=[wt.HANDLE]
    close.restype=wt.BOOL
    handle=create(str(path),0x80000000,0,None,3,128,None)
    if handle==ctypes.c_void_p(-1).value:
        raise OSError("File busy or unavailable. Close the draft before writing: "+str(path))
    try: yield
    finally: close(handle)

def publish_file(src,dst,oldhash,newhash):
    tmp=dst.with_name(".local-edit-"+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("xb") as out:
            out.write(src.read_bytes())
            out.flush()
            os.fsync(out.fileno())
        require(sha(tmp)==newhash and sha(dst)==oldhash,"Concurrent change")
        os.replace(tmp,dst)
    finally:
        if tmp.exists():tmp.unlink()

def commit(folder,job,token,restore=False):
    folder,job=locations(folder,job)
    record,base=load_base(folder,job)
    manifest=read(job/"review.json")
    require(token==digest(manifest) and digest(record)==manifest["base"],"Wrong review token or edited manifest")
    before=record["before"]
    patch=manifest["patch"]
    require(set(patch)=={p for k in manifest["documents"] for p in base.groups[k]} and MAIN in patch,"Unexpected patch")
    require(snapshot(job/"staged")==patch,"Staged changes no longer match review")
    if not restore:
        for media,h in manifest["assets"].items():
            require(sha(media)==h and not Path(media).is_relative_to(job),"New media moved or changed")
    lock=folder/LOCK
    has_lock=LOCK in before
    require(lock.exists()==has_lock and (not has_lock or sha(lock)==before[LOCK]),"Draft lock changed")
    def state():
        return snapshot(folder,skip_lock=has_lock)
    expected={k:v for k,v in before.items() if k!=LOCK}
    after={**expected,**patch}
    goal=expected if restore else after
    src=job/("backup" if restore else "staged")
    undo=job/("staged" if restore else "backup")
    guard=exclusive(lock) if has_lock else contextlib.nullcontext()
    with guard:
        for rel in patch:
            with exclusive(folder/rel):pass
        start=state()
        if restore:
            require(set(start)==set(expected) and all(start[k] in (expected[k],after[k]) for k in start),"Unrelated changes detected. Do not restore over them.")
        else:
            require(start==expected,"Draft changed since backup. Start again.")
        order=sorted((k for k in patch if start[k]!=goal[k]),key=lambda k:(k==MAIN,k.endswith(MAIN),k))
        if not order:return {"already_at_requested_state":True}
        journal=job/("transaction-"+str(time.time_ns())+".jsonl")
        changed=[]
        with journal.open("x",encoding="utf-8") as log:
            def note(data):
                log.write(compact(data)+"\n")
                log.flush()
                os.fsync(log.fileno())
            note({"op":"restore" if restore else "apply","order":order,"review":token})
            try:
                for rel in order:
                    publish_file(src/rel,folder/rel,start[rel],goal[rel])
                    changed.append(rel)
                    note({"written":rel})
                require(state()==goal,"Final file hash mismatch")
                result=Draft(folder)
                require((result.project,result.timeline)==(base.project,base.timeline),"Project identity changed")
                for k in base.docs:
                    wanted=digest(base.docs[k]) if restore else manifest["documents"].get(k,digest(base.docs[k]))
                    require(digest(result.docs[k])==wanted,"Read-back mismatch: "+k)
                note({"verified":True})
            except BaseException:
                for rel in reversed(changed):
                    try:
                        if sha(folder/rel)==goal[rel]:
                            publish_file(undo/rel,folder/rel,goal[rel],start[rel])
                    except OSError:pass
                require(state()==start,"Rollback incomplete, preserve job and inspect transaction journal: "+str(job))
                note({"reverted":True})
                raise
    return {"verified":True,"mode":"restore" if restore else "apply","changed":changed,"backup":str(job/"backup"),"draft":str(folder),"sha256":sha(folder/MAIN)}

def cli():
    parser=argparse.ArgumentParser()
    commands=parser.add_subparsers(dest="op",required=True)
    for op in ("inspect","prepare","stage","apply","restore"):
        sub=commands.add_parser(op)
        sub.add_argument("--draft",type=Path,required=True)
        if op=="inspect":
            sub.add_argument("--start",type=float)
            sub.add_argument("--end",type=float)
        else:sub.add_argument("--job",type=Path,required=True)
        if op=="stage":sub.add_argument("--plan",type=Path,required=True)
        if op in ("apply","restore"):sub.add_argument("--review",required=True)
    args=parser.parse_args()
    if args.op=="inspect":return Draft(args.draft.resolve(strict=True)).info(args.start,args.end)
    if args.op=="prepare":return prepare(args.draft,args.job)
    if args.op=="stage":return stage(args.draft,args.job,lambda draft:apply_plan(draft,read(args.plan)))
    return commit(args.draft,args.job,args.review,args.op=="restore")

if __name__=="__main__":
    try: print(json.dumps(cli(),ensure_ascii=False,indent=2))
    except Exception as e:
        print(f"{type(e).__name__}: {e}",file=sys.stderr)
        sys.exit(1)
