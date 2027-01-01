"""Install a fresh local copy. No downloads, upgrades or changes to existing skills."""

import argparse
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile


SOURCE = Path(__file__).resolve().parent
NAME = "jianying-local-edit"


def install(parent):
    # Check the source before making any destination directories.
    try:
        doctor = runpy.run_path(str(SOURCE / "scripts" / "doctor.py"))
    except (OSError, ImportError, SyntaxError):
        raise RuntimeError("缺少预检脚本，请重新解压 / Extract the complete skill package.") from None

    result = doctor["inspect_package"](SOURCE)
    doctor["show"](result)
    if not result["ok"]:
        raise RuntimeError("预检失败 / Preflight failed.")

    parent = parent.resolve()
    target = parent / NAME
    if parent.name.lower() == NAME or target.is_relative_to(SOURCE) or SOURCE.is_relative_to(target):
        raise RuntimeError("请选择技能外的父目录 / Choose a parent folder outside the source skill.")
    if os.path.lexists(target):
        raise RuntimeError("已有同名目录或文件，未覆盖 / Target exists. Choose a different --dest parent.")

    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent, prefix=".jy-install-") as folder:
        stage = Path(folder) / NAME
        for name in doctor["FILES"]:
            output = stage / name
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCE / name, output)

        check = stage / "scripts" / "check_install.py"
        print("正在用临时草稿自检… / Testing a disposable draft…", flush=True)
        tested = subprocess.run(
            [sys.executable, "-I", "-B", "-X", "utf8", check],
            cwd=stage, capture_output=True, timeout=120,
            env={**os.environ, "PYTHONPATH": "", "PYTHONNOUSERSITE": "1", "LOCALAPPDATA": folder},
        )
        if tested.returncode:
            raise RuntimeError("自检失败，请在源目录运行 scripts/check_install.py 查看原因。"
                               " / Self-test failed. Run scripts/check_install.py from the source.")
        # Same-volume Windows rename refuses even an empty destination created during testing.
        stage.rename(target)
    print(f"[OK] 安装与自检完成 / Installed and verified: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dest", type=Path, metavar="PARENT",
                       help="Install into PARENT/jianying-local-edit (a new folder).")
    group.add_argument("--user", action="store_true", help="Install under ~/.agents/skills.")
    args = parser.parse_args()
    try:
        install(Path.home() / ".agents" / "skills" if args.user else args.dest)
    except RuntimeError as exc:
        sys.exit(str(exc))
    except subprocess.TimeoutExpired:
        sys.exit("自检超时，未安装 / Self-test timed out. No skill installed.")
    except OSError as exc:
        sys.exit(f"安装失败，请检查路径、权限及磁盘空间 / Check destination and permissions ({exc}).")


if __name__ == "__main__":
    main()
