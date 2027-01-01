"""Exercise a trusted local build: check archive bytes, install, preview, apply, restore."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from package import NAME, SKILL, ROOT, SOURCE_ONLY, CHECKS, collect


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def contents(path, reference):
    with zipfile.ZipFile(path) as z:
        require(len(z.infolist()) == len(reference), "Unexpected ZIP member count")
        for name, data in reference.items():
            require(z.read(NAME + "/" + name) == data, f"ZIP mismatch: {name}")


def verify(dist, no_probe):
    checksums = {}
    for line in (dist / "SHA256SUMS.txt").read_text("ascii").splitlines():
        h, name = line.split("  ", 1)
        checksums[name] = h
    skill = collect(SKILL, CHECKS["FILES"])
    source = collect(ROOT, SOURCE_ONLY)
    source.update({f"skills/{NAME}/{k}": v for k, v in skill.items()})
    version = CHECKS["inspect_package"]()["skill_version"]
    for kind, manifest in (("source", source), ("skill", skill)):
        path = dist / f"{NAME}-{version}-{kind}.zip"
        require(hashlib.sha256(path.read_bytes()).hexdigest() == checksums[path.name], "ZIP hash mismatch")
        contents(path, manifest)

    with tempfile.TemporaryDirectory(prefix="jy-验收 ") as temp:
        root = Path(temp).resolve()
        with zipfile.ZipFile(path) as z:
            z.extractall(root / "解压")
        extracted = root / "解压" / NAME
        parent = root / "test skills"
        installed = parent / NAME
        env = dict(os.environ, USERPROFILE=temp, HOME=temp, LOCALAPPDATA=temp,
                   PYTHONPATH="", JY_MATE_HOME=str(root / "unused"), PYTHONNOUSERSITE="1")
        if no_probe:
            env["PATH"] = ""

        def call(script, *args, error=None):
            proc = subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", script, *args],
                                  cwd=root, env=env, capture_output=True, encoding="utf8", timeout=150)
            if error:
                require(proc.returncode != 0 and error in proc.stderr, error)
            else:
                require(proc.returncode == 0, proc.stderr)
            return proc.stdout

        call(extracted / "install.py", "--dest", parent)
        call(extracted / "install.py", "--dest", parent, error="Target exists")
        report = json.loads(call(installed / "scripts/doctor.py", "--json"))
        require(report["ok"], "Preflight failed")
        if no_probe:
            require(not report["ffprobe_found"], "Unexpected ffprobe")
        cli = installed / "scripts/demo.py"
        rows = json.loads((installed / "demo/cases.json").read_text("utf-8"))
        require([r["id"] for r in rows] == [f"{i:02d}" for i in range(1, 21)], "Expected cases 01–20")
        passed, unavailable = [], []
        for row in rows:
            key = row["id"]
            work = root / ("练习 " + key)
            if any(op["op"] == "replace" for op in row["edits"]) and not report["ffprobe_found"]:
                call(cli, "preview", key, "--work", work, error="Missing ffprobe")
                require(not work.exists(), "Failed preflight created a work directory")
                unavailable.append(key)
                continue
            preview = json.loads(call(cli, "preview", key, "--work", work))
            original = {p.name: p.read_bytes() for p in (work / "job/backup").iterdir()}

            def draft():
                return {p.name: p.read_bytes() for p in (work / "copy").iterdir()}

            require(preview["preview_unchanged"] and draft() == original, "Preview changed copy")
            require(not preview["diff"]["unresolved_paths"], "Missing media")
            require(preview["review"] in (work / "preview.txt").read_text("utf-8-sig"), "Review missing")
            args = ("--work", work, "--review", preview["review"])
            applied = json.loads(call(cli, "apply", *args))
            require(applied["verified"] and applied["changed"] and draft() != original, "Apply failed")
            readback = json.loads(call(installed / "scripts/jy.py", "inspect",
                                       "--draft", work / "copy", "--start", "0"))
            require(readback["tracks"] == applied["tracks"], "CLI readback mismatch")
            restored = json.loads(call(cli, "restore", *args))
            require(restored["byte_identical"] and restored["changed"] and draft() == original, "Restore failed")
            passed.append(key)
        for directory in [extracted, installed]:
            files = {p.relative_to(directory).as_posix(): p.read_bytes()
                     for p in directory.rglob("*") if p.is_file()}
            require(files == skill, "Unexpected changes in the installed or extracted skill")
        return dict(environment=report, zip_hashes=True, source_files=len(source), skill_files=len(skill),
                    install=True, overwrite_refused=True, original_unchanged=True,
                    preview_apply_readback_restore=passed, refused_without_ffprobe=unavailable)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--no-probe", action="store_true", help="Exercise the fallback with an empty PATH")
    args = parser.parse_args()
    print(json.dumps(verify(args.dist.resolve(), args.no_probe), indent=2))
