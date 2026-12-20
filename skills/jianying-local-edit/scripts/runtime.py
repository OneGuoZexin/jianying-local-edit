"""Prepare the pinned, local Jianying compatibility runtime. Never execute the installer."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, tempfile

VERSION = "11.5.0.14471"
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home()))/"Codex"/"JianyingLocalEdit"/VERSION
URL = "https://lf3-package.vlabstatic.com/obj/faceu-packages/Jianying_11_5_0_14471_jianyingpro_0_creatortool.exe"
PACKAGE = "e0b4c1002bc616d2fe11e5704089e1631f0ec2f72238715a37f5112f71d4df05"
DLLS = json.loads(Path(__file__).with_name("runtime_hashes.json").read_text("utf-8"))

def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def verify(directory=CACHE):
    require(directory.is_dir(), "Run scripts/runtime.py setup first")
    require({p.name.lower() for p in directory.glob('*.dll')} == {k.lower() for k in DLLS},
            "Unexpected or missing runtime DLL. Check the cache before using it.")
    for name, expected in DLLS.items():
        require(sha(directory/name)==expected, "Runtime hash mismatch: "+name)
    return directory

def setup(package=None):
    if CACHE.exists():
        return verify()
    archiver=Path(os.environ["ProgramFiles"])/"7-Zip"/"7z.exe"
    require(archiver.is_file(),"7-Zip CLI required for setup")
    CACHE.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='setup-',dir=CACHE.parent) as dirname:
        folder=Path(dirname)
        if package is None:
            package=folder/'package.exe'
            curl=Path(os.environ["SystemRoot"])/"System32"/"curl.exe"
            subprocess.run([str(curl),"-fsSL","--proto","=https","--proto-redir","=https",
                            "--max-time","240","--retry","1","-o",str(package),URL],check=True)
        require(sha(package)==PACKAGE, "Official package hash mismatch")
        names=[str(Path("JYPacket")/VERSION/name) for name in DLLS]
        out=folder/'codec'
        subprocess.run([str(archiver),"e","-y","-bd","-o"+str(out),str(package),*names],
                       check=True,stdout=subprocess.DEVNULL)
        verify(out)
        out.rename(CACHE)
    return verify()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['check','setup'])
    parser.add_argument('--package',type=Path)
    args=parser.parse_args()
    print(verify() if args.action=='check' else setup(args.package))
