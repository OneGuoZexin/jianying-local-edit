"""Install the optional plain-JSON draft builder into a private Windows directory."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

COMMIT = "c2557cad9f8899f9be5e508b1881841a9494ab1f"
VERSION = COMMIT[:7] + "-v1"
ARCHIVE = "https://codeload.github.com/Hommy-master/capcut-mate/zip/" + COMMIT
# Pin the actual selected source contents, independent of GitHub's ZIP compression.
SOURCE_SHA256 = "c910f389e560f25feb61b9ce1c17e7fffa2b5f3ffa62c1c30703ea37d4aaa9b0"
WHEEL = ("https://files.pythonhosted.org/packages/e7/26/9d50c2a330541bc36c0ea7ce29eeff5b"
         "0c35c2624139660df8bcfa9ae3ce/pymediainfo-7.0.1-py3-none-win_amd64.whl")
WHEEL_SHA256 = "13224fa7590e198763b8baf072e704ea81d334e71aa32a469091460e243893c7"
INSTALL_SHA256 = "97a07e19ebd3d1f1ff7d300a6e75afca8a52708666cc8dc71fe78f358e6f8b93"
INDEXES = ("sticker", "bubble", "glow", "text_template")


def home():
    value = os.getenv("JY_MATE_HOME")
    base = Path(value) if value else Path(os.environ["LOCALAPPDATA"]) / "JianyingLocalEdit" / "mate" / VERSION
    if not base.is_absolute() or str(base).startswith("\\\\"):
        raise ValueError("JY_MATE_HOME 必须为本机绝对路径")
    return base


def digest(files):
    h = hashlib.sha256()
    for name in sorted(files):
        data = files[name]
        h.update(name.encode("utf-8") + b"\0" + len(data).to_bytes(8, "big") + data)
    return h.hexdigest()


def selected_source(archive):
    base = "capcut-mate-" + COMMIT + "/"
    lib = base + "src/pyJianYingDraft/"
    with zipfile.ZipFile(archive) as z:
        files = {name: z.read(base + name) for name in ("LICENSE", "NOTICE")}
        for name in INDEXES:
            files[name + ".json"] = z.read(base + "config/" + name + ".json")
        files["text_effect_map_generated.py"] = z.read(base + "src/service/text_effect_map_generated.py")
        for name in z.namelist():
            if (name.startswith(lib) and name.endswith((".py", ".json"))
                    and name != lib + "jianying_controller.py"):
                files["matejy/" + name[len(lib):]] = z.read(name)
    return files


def prepare(archive, wheel):
    files = selected_source(archive)
    if digest(files) != SOURCE_SHA256:
        raise ValueError("capcut-mate 源码校验失败，请使用指定提交的官方 ZIP")
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != WHEEL_SHA256:
        raise ValueError("pymediainfo 7.0.1 Windows x64 wheel 校验失败")
    init = "matejy/__init__.py"
    original = b"ISWIN = (sys.platform == 'win32')"
    if files[init].count(original) != 1:
        raise ValueError("上游入口与预期不符")
    files[init] = files[init].replace(original, b"ISWIN = False  # Modified: local draft-only adapter, no GUI")
    # Retain upstream LICENSE, NOTICE and the wheel's own licenses.
    with zipfile.ZipFile(wheel) as z:
        for name in z.namelist():
            if name.startswith(("pymediainfo/", "pymediainfo-7.0.1.dist-info/")) and not name.endswith("/"):
                files[name] = z.read(name)
    if digest(files) != INSTALL_SHA256:
        raise ValueError("安装文件校验失败")
    return files


def verify(root):
    manifest = root / "installed.json"
    if not manifest.is_file():
        raise FileNotFoundError(f"可选组件未安装，请先执行 mate_setup.py。目标目录为 {root}")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("version") != VERSION:
        raise ValueError("组件版本不匹配，请设置新的 JY_MATE_HOME 后重装")
    files = {}
    for name in data["files"]:
        file = (root / name).resolve()
        if not file.is_relative_to(root.resolve()) or not file.is_file():
            raise ValueError("组件文件缺失，请设置新的 JY_MATE_HOME 后重装")
        files[name] = file.read_bytes()
    if digest(files) != INSTALL_SHA256:
        raise ValueError("组件文件已变化，请设置新的 JY_MATE_HOME 后重装")
    return root


def download(url, dest):
    with urllib.request.urlopen(url, timeout=90) as response, dest.open("xb") as f:
        shutil.copyfileobj(response, f)
    return dest


def install(archive=None, wheel=None):
    if sys.platform != "win32" or sys.maxsize <= 2 ** 32 or platform.machine().lower() not in ("amd64", "x86_64"):
        raise OSError("此安装器仅支持 Windows x64 和 64 位 Python")
    root = home()
    if root.exists():
        return verify(root)
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent, prefix=".mate-install-") as tmp:
        temp = Path(tmp)
        archive = archive or download(ARCHIVE, temp / "source.zip")
        wheel = wheel or download(WHEEL, temp / "pymediainfo.whl")
        files = prepare(archive, wheel)
        stage = temp / "runtime"
        for name, data in files.items():
            file = stage / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        (stage / "installed.json").write_text(json.dumps(
            {"version": VERSION, "commit": COMMIT, "files": sorted(files)}, indent=2), encoding="utf-8")
        verify(stage)
        stage.rename(root)  # Windows rename fails if another installer has won the race.
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="固定提交的 capcut-mate 源码 ZIP")
    parser.add_argument("--wheel", type=Path, help="pymediainfo 7.0.1 win_amd64 wheel")
    parser.add_argument("--check", action="store_true", help="只核验，不联网")
    args = parser.parse_args()
    try:
        print(verify(home()) if args.check else install(args.archive, args.wheel))
    except Exception as exc:
        sys.exit(f"安装检查失败：{exc}")
