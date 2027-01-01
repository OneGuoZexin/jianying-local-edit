"""Exercise the offline installer without using a real skill home."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import unittest
from unittest.mock import Mock, patch


NAME = "jianying-local-edit"
SKILL = Path(__file__).resolve().parents[1] / "skills" / NAME
DOCTOR = Path("scripts") / "doctor.py"
FILES = runpy.run_path(str(SKILL / DOCTOR))["FILES"]
SUPPORTED = (sys.platform == "win32" and sysconfig.get_platform() == "win-amd64"
             and sys.version_info[:2] == (3, 11) and sys.implementation.name == "cpython")


class InstallationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.dest = self.work / "新安装 01"
        self.src = self.work / "解压文件" / NAME
        for name in FILES:
            target = self.src / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SKILL / name, target)

    def invoke(self, script, *args, success=True, **env):
        child = dict(os.environ, USERPROFILE=str(self.work), HOME=str(self.work),
                     LOCALAPPDATA=str(self.work), PYTHONPATH="")
        child.update(env)
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", self.src / script, *args],
            cwd=self.work, env=child, capture_output=True, encoding="utf-8", timeout=150,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def test_report_is_path_free_and_probe_optional(self):
        result = self.invoke(DOCTOR, "--json", success=SUPPORTED, PATH="")
        report = json.loads(result.stdout)
        self.assertEqual(report["ok"], SUPPORTED)
        self.assertFalse(report["ffprobe_found"])
        self.assertTrue(report["skill_version"])
        self.assertEqual(report["invalid_files"], [])
        self.assertNotIn(self.work.name, result.stdout)
        self.assertNotIn(json.dumps(str(Path.home()))[1:-1], result.stdout)

    def test_missing_file(self):
        missing = "demo/media/orbit.mp4"
        (self.src / missing).unlink()
        report = json.loads(self.invoke(DOCTOR, "--json", success=False).stdout)
        self.assertEqual(report["invalid_files"], [missing])
        self.invoke("install.py", "--dest", self.dest, success=False)
        self.assertFalse(self.dest.exists())

    def test_no_default_target(self):
        result = self.invoke("install.py", success=False)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.work / ".agents").exists())

    def test_missing_doctor(self):
        (self.src / DOCTOR).unlink()
        result = self.invoke("install.py", "--dest", self.dest, success=False)
        self.assertIn("Extract the complete", result.stderr)
        self.assertFalse(self.dest.exists())

    def test_explicit_user_selects_user_skills_root(self):
        # Substitute both home and the installation call. No user directory is accessed.
        main = runpy.run_path(str(self.src / "install.py"))["main"]
        install = Mock()
        with patch.object(Path, "home", return_value=self.work), \
                patch.object(sys, "argv", ["install.py", "--user"]), \
                patch.dict(main.__globals__, {"install": install}):
            main()
        install.assert_called_once_with(self.work / ".agents" / "skills")

    @unittest.skipUnless(SUPPORTED, "Offline install requires CPython 3.11 on Windows x64")
    def test_fresh_install_and_collision(self):
        (self.src / "demo/private.txt").write_bytes(b"private")
        (self.src / "scripts/notes.py").write_bytes(b"# local")
        self.invoke("install.py", "--dest", self.dest, PATH="")
        target = self.dest / NAME
        installed = {f.relative_to(target).as_posix() for f in target.rglob("*") if f.is_file()}
        self.assertEqual(installed, set(FILES))
        for name in FILES:
            self.assertEqual((target / name).read_bytes(), (self.src / name).read_bytes(), name)
        marker = target / "SKILL.md"
        marker.write_bytes(b"customized")
        result = self.invoke("install.py", "--dest", self.dest, success=False)
        self.assertIn("Target exists", result.stderr)
        self.assertEqual(marker.read_bytes(), b"customized")

    @unittest.skipUnless(SUPPORTED, "Offline install requires CPython 3.11 on Windows x64")
    def test_reject_nested_target(self):
        nested = self.src / "child"
        result = self.invoke("install.py", "--dest", nested, success=False)
        self.assertIn("outside", result.stderr)
        self.assertFalse(nested.exists())

    @unittest.skipUnless(SUPPORTED, "Offline install requires CPython 3.11 on Windows x64")
    def test_failed_self_test_does_not_publish(self):
        (self.src / "scripts/check_install.py").write_text("raise SystemExit(2)", encoding="utf-8")
        result = self.invoke("install.py", "--dest", self.dest, success=False)
        self.assertIn("Self-test failed", result.stderr)
        self.assertEqual(list(self.dest.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
