"""Offline, path-free preflight. Never loads a draft or launches external tools."""

import argparse
import json
from pathlib import Path
import re
import shutil
import stat
import sys
import sysconfig


ROOT = Path(__file__).resolve().parents[1]
# Shared with the installer and package builder. Do not glob a working skill.
FILES = (
    "SKILL.md", "README.md", "LICENSE", "THIRD_PARTY.md", "install.py", "install.cmd",
    "agents/openai.yaml",
    "references/mate.md", "references/operations.md", "references/runtime.md",
    "references/examples.md",
    "scripts/check_install.py", "scripts/doctor.py", "scripts/demo.py",
    "scripts/draft.py", "scripts/edits.py", "scripts/jy.py",
    "scripts/mate.py", "scripts/mate_setup.py", "scripts/runtime.py",
    "scripts/runtime_hashes.json",
    "scripts/formatlib/LICENSE", "scripts/formatlib/__init__.py",
    "scripts/formatlib/draft_codec.py", "scripts/formatlib/draft_crypto.py",
    "demo/README.md", "demo/cases.json",
    "demo/media/orbit.mp4", "demo/media/tide.mp4",
    "demo/media/pulse.wav", "demo/media/drop.wav",
    "demo/project/draft_content.json", "demo/project/draft_meta_info.json",
)


def usable(root, name):
    """Require regular files inside the package, including real parent folders."""
    path = root
    try:
        for part in Path(name).parts:
            path /= part
            info = path.lstat()
            if (stat.S_ISLNK(info.st_mode) or
                    getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                return False
        return stat.S_ISREG(info.st_mode) and (info.st_size > 0 or name.endswith("/__init__.py"))
    except OSError:
        return False


def inspect_package(root=ROOT):
    invalid = [name for name in FILES if not usable(root, name)]
    version = None
    if "SKILL.md" not in invalid:
        try:
            metadata = (root / "SKILL.md").read_text(encoding="utf-8-sig").split("\n---", 1)[0]
            match = re.search(r"""(?m)^[ \t]+version:\s*["']?([0-9][a-zA-Z0-9.+-]{0,40})["']?\s*$""",
                              metadata)
            if match:
                version = match.group(1)
        except (OSError, UnicodeError):
            pass
        if version is None:
            invalid.append("SKILL.md")
    supported = (sys.platform == "win32" and sysconfig.get_platform() == "win-amd64"
                 and sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 11))
    return {
        "ok": supported and not invalid,
        "skill_version": version,
        "python": ".".join(map(str, sys.version_info[:3])),
        "windows_build": sys.getwindowsversion().build if sys.platform == "win32" else None,
        "windows_x64": sys.platform == "win32" and sysconfig.get_platform() == "win-amd64",
        "supported": supported,
        "invalid_files": invalid,
        "ffprobe_found": bool(shutil.which("ffprobe")),
    }


def show(result):
    print(f"jianying-local-edit {result['skill_version'] or '?'} | Python {result['python']}")
    if result["supported"]:
        print(f"[OK] Windows x64 (build {result['windows_build']}) / CPython 3.11")
    else:
        print("[FAIL] 需要 Windows x64 和 64 位 Python 3.11 / Use Windows x64 and CPython 3.11 x64.")
    if result["invalid_files"]:
        print("[FAIL] 缺失或无效，请重新解压 / Missing or invalid. Extract a fresh copy.")
        for name in result["invalid_files"]:
            print(f"  {name}")
    else:
        print("[OK] 必需文件齐全 / Required files present")
    if result["ffprobe_found"]:
        print("[OK] 已找到 ffprobe / ffprobe located")
    else:
        print("[OPTIONAL] 未找到 ffprobe，替换媒体前请安装 / Add ffprobe to PATH for media replacement.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print a report without local paths.")
    args = parser.parse_args()
    result = inspect_package()
    if args.json:
        print(json.dumps(result))
    else:
        show(result)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
