"""Build two offline ZIPs solely from reviewed, explicit paths. No publish step."""
import argparse
import hashlib
from pathlib import Path
import re
import runpy
import stat
import zipfile


ROOT = Path(__file__).resolve().parents[1]
NAME = "jianying-local-edit"
SKILL = ROOT / "skills" / NAME
CHECKS = runpy.run_path(str(SKILL / "scripts/doctor.py"))
SOURCE_ONLY = """
.gitattributes .gitignore LICENSE README.md README.en.md CONTRIBUTING.md CHANGELOG.md
.github/ISSUE_TEMPLATE/bug_report.yml .github/ISSUE_TEMPLATE/feature_request.yml
.github/ISSUE_TEMPLATE/config.yml .github/PULL_REQUEST_TEMPLATE.md .github/workflows/windows.yml
docs/installation.md docs/compatibility.md docs/media.md docs/priorities.md
docs/troubleshooting.md docs/maintenance.md docs/compare.jpg docs/case-20.mp4
tests/test_mate_captions.py tests/test_mate_portable.py tests/test_smoke.py
tests/test_demo.py tests/test_install.py tests/test_recovery.py
tools/make_media.py tools/make_project.py tools/package.py tools/preview.py tools/verify_zip.py
""".split()


def collect(root, names):
    files = {}
    for name in names:
        if not CHECKS["usable"](root, name) or name in files:
            raise ValueError(f"Missing, linked or duplicate file: {name}")
        data = (root / name).read_bytes()
        if name.endswith(".cmd"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        elif not name.endswith((".mp4", ".wav", ".jpg")) and "/formatlib/" not in name:
            data = data.replace(b"\r\n", b"\n")
            text = data.decode("utf-8")
            if re.search(r"(?i)[a-z]:[/\\]+(?:Users|Documents|Temp|AppData|CodexData)[/\\]|"
                         r"[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|github_pat_[\w]{15,}|-----BEGIN [A-Z ]*PRIVATE KEY", text):
                raise ValueError("Check for local data in " + name)
        files[name] = data
    return files


def write_zip(path, contents):
    with zipfile.ZipFile(path, "x") as z:
        for name, data in sorted(contents.items()):
            info = zipfile.ZipInfo(f"{NAME}/{name}", date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or len(z.namelist()) != len(contents):
            raise ValueError("Bad archive")
    return hashlib.sha256(path.read_bytes()).hexdigest() + "  " + path.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new directory outside the skill")
    dest = parser.parse_args().out.resolve()
    if dest.is_relative_to(SKILL.resolve()):
        raise ValueError("Choose a path outside the skill")
    result = CHECKS["inspect_package"](SKILL)
    if not result["ok"]:
        raise ValueError(result)
    stem = NAME + "-" + result["skill_version"]
    skill = collect(SKILL, CHECKS["FILES"])
    source = collect(ROOT, SOURCE_ONLY)
    source.update({f"skills/{NAME}/{k}": v for k, v in skill.items()})
    dest.mkdir(parents=True, exist_ok=False)
    hashes = [write_zip(dest / (stem + "-skill.zip"), skill),
              write_zip(dest / (stem + "-source.zip"), source)]
    (dest / "SHA256SUMS.txt").write_text("\n".join(hashes) + "\n", encoding="ascii", newline="\n")
    print(*hashes, sep="\n")


if __name__ == "__main__":
    main()
