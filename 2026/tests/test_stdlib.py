"""Offline setup/cache checks and a real compiler/linker integration fixture."""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

SOURCE_ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stdlib_runner", SOURCE_ROOT / "aoc.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
COMPILER = shutil.which(os.environ.get("FC", "gfortran"))
ARCHIVER = shutil.which("ar")


class StdlibChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="aoc stdlib ")
        self.addCleanup(self.cleanup)
        self.root = Path(self.temporary.name) / "2026"
        (self.root / "days").mkdir(parents=True)
        self.source = self.root / "days/day01.f"
        self.source.write_text("      program test\n      end\n")
        root_patch = patch.object(runner, "ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.identity = {"path": "compiler", "version": "GNU test", "target": "test-target",
                         "flags": runner.STDLIB_FLAGS}

    def cleanup(self):
        for attempt in range(20):
            try:
                self.temporary.cleanup()
                return
            except (PermissionError, NotADirectoryError):
                if os.name != "nt" or attempt == 19:
                    raise
                time.sleep(0.1)

    def cache(self, ready=True):
        folder, identity = runner.stdlib_cache("compiler")
        for name in ["include/stdlib_sorting.mod", "include/stdlib_hashmaps.mod", "lib/libstdlib.a"]:
            path = folder / "install" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        if ready:
            (folder / "ready.json").write_text(json.dumps(
                {"revision": runner.STDLIB_REVISION, "compiler": identity}))
        return folder

    def fake_download(self, url, target, checksum):
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.suffix == ".zip":
            with zipfile.ZipFile(target, "w") as bundle:
                bundle.writestr(f"stdlib-{runner.STDLIB_REVISION}/fpm.toml",
                                'name="stdlib"\n[dev-dependencies]\ntest-drive.git="test"\n'
                                '[preprocess]\n[preprocess.cpp]\nsuffixes=[".F90"]\n')
        else:
            target.write_bytes(b"fixture")

    def test_plain_sources_need_no_setup_or_compiler_probe(self):
        with patch.object(runner, "compiler_identity") as identify:
            self.assertEqual(runner.stdlib_arguments("compiler", self.source), [])
            identify.assert_not_called()

    def test_stdlib_use_requires_setup_but_comments_do_not(self):
        for statement in ["      use stdlib_sorting", "      USE :: STDLIB_HASHMAPS",
                          "      use, non_intrinsic :: stdlib_sorting"]:
            with self.subTest(statement=statement):
                self.source.write_text(statement + "\n")
                with self.assertRaisesRegex(runner.AocError, "setup stdlib"):
                    runner.stdlib_arguments("compiler", self.source)
        for comment in ["C     use stdlib_sorting", "      ! use stdlib_sorting"]:
            self.source.write_text(comment + "\n")
            self.assertEqual(runner.stdlib_arguments("compiler", self.source), [])

    def test_only_a_complete_matching_cache_is_linked(self):
        self.source.write_text("      use stdlib_sorting\n")
        with patch.object(runner, "compiler_identity", return_value=self.identity):
            folder = self.cache(ready=False)
            with self.assertRaisesRegex(runner.AocError, "setup stdlib"):
                runner.stdlib_arguments("compiler", self.source)
            self.cache()
            self.assertEqual(runner.stdlib_arguments("compiler", self.source), [
                "-I", str(folder / "install/include"),
                "-L", str(folder / "install/lib"), "-lstdlib"])
            (folder / "install/lib/libstdlib.a").unlink()
            with self.assertRaisesRegex(runner.AocError, "setup stdlib"):
                runner.stdlib_arguments("compiler", self.source)

    def test_changed_compiler_or_revision_does_not_reuse_module_files(self):
        self.source.write_text("      use stdlib_sorting\n")
        with patch.object(runner, "compiler_identity", return_value=self.identity):
            folder = self.cache()
            metadata = json.loads((folder / "ready.json").read_text())
            metadata["revision"] = "old-revision"
            (folder / "ready.json").write_text(json.dumps(metadata))
            with self.assertRaisesRegex(runner.AocError, "setup stdlib"):
                runner.stdlib_arguments("compiler", self.source)
            self.cache()
        changed = dict(self.identity, version="GNU newer")
        with patch.object(runner, "compiler_identity", return_value=changed):
            with self.assertRaisesRegex(runner.AocError, "setup stdlib"):
                runner.stdlib_arguments("compiler", self.source)
            self.source.write_text("      program test\n      end\n")
            self.assertEqual(runner.stdlib_arguments("compiler", self.source), [])

    def test_completed_setup_is_reused_without_network_or_build(self):
        with patch.object(runner, "compiler_identity", return_value=self.identity), \
                patch.object(runner, "compiler_command", return_value="compiler"), \
                patch.object(runner, "download_dependency") as download, \
                patch.object(runner, "setup_step") as step, contextlib.redirect_stdout(io.StringIO()):
            self.cache()
            runner.setup_stdlib()
            download.assert_not_called()
            step.assert_not_called()

    def test_setup_is_not_marked_ready_until_the_probe_runs(self):
        with patch.object(runner, "compiler_identity", return_value=self.identity), \
                patch.object(runner, "compiler_command", return_value="compiler"), \
                patch.object(runner.shutil, "which", return_value="fpm"), \
                patch.object(runner, "download_dependency", side_effect=self.fake_download), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            folder, _ = runner.stdlib_cache("compiler")
            calls = []

            def step(command, cwd, log, env=None):
                calls.append(command)
                self.assertFalse((folder / "ready.json").exists())
                self.cache(ready=False)
                if len(calls) == 3:
                    raise runner.AocError("probe failed")

            with patch.object(runner, "setup_step", side_effect=step):
                with self.assertRaisesRegex(runner.AocError, "probe failed"):
                    runner.setup_stdlib()
            self.assertEqual(len(calls), 3)
            self.assertFalse(runner.stdlib_ready(folder, self.identity))
            manifest = (folder / "src/fpm.toml").read_text()
            self.assertNotIn("test-drive", manifest)
            self.assertIn("auto-tests = false", manifest)
            with patch.object(runner, "setup_step", side_effect=lambda *args: None):
                runner.setup_stdlib()
            self.assertTrue(runner.stdlib_ready(folder, self.identity))

    def test_download_checksums_and_reuses_valid_downloads(self):
        target = self.root / ".deps/downloads/fixture.zip"
        payload = b"download fixture"
        digest = hashlib.sha256(payload).hexdigest()
        with patch.object(runner.shutil, "which", return_value=None), \
                patch.object(runner.urllib.request, "urlopen", return_value=io.BytesIO(payload)), \
                contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(runner.AocError, "Checksum mismatch"):
                runner.download_dependency("https://example.invalid/fixture", target, "wrong")
            self.assertFalse(target.exists())
            self.assertFalse(target.with_name(target.name + ".download").exists())
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        with patch.object(runner.urllib.request, "urlopen") as request, \
                patch.object(runner.subprocess, "run") as command:
            runner.download_dependency("https://example.invalid/fixture", target, digest)
            request.assert_not_called()
            command.assert_not_called()

    @unittest.skipUnless(COMPILER and ARCHIVER, "gfortran and ar are required")
    def test_run_and_test_link_a_cached_external_module_with_spaced_paths(self):
        shutil.copy2(SOURCE_ROOT / "aoc.py", self.root / "aoc.py")
        folder, identity = runner.stdlib_cache(COMPILER)
        include = folder / "install/include"
        library = folder / "install/lib"
        include.mkdir(parents=True)
        library.mkdir(parents=True)
        fixture = folder / "external.f90"
        # Deliberately not a sorting implementation: this verifies external linkage.
        fixture.write_text("""module stdlib_sorting
contains
subroutine ord_sort(values)
integer :: values(:)
values = values + 40
end subroutine
end module
module stdlib_hashmaps
integer, parameter :: fixture_version = 1
end module
""")
        obj = folder / "external.o"
        subprocess.run([COMPILER, "-c", str(fixture), "-J", str(include), "-o", str(obj)],
                       cwd=folder, check=True, capture_output=True)
        subprocess.run([ARCHIVER, "rcs", str(library / "libstdlib.a"), str(obj)],
                       cwd=folder, check=True, capture_output=True)
        (folder / "ready.json").write_text(json.dumps(
            {"revision": runner.STDLIB_REVISION, "compiler": identity}))
        self.source.write_text("""      PROGRAM LINKCHK
      USE STDLIB_SORTING, ONLY: ORD_SORT
      IMPLICIT NONE
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)
      INTEGER VALUES(2)
      DATA VALUES /1,2/
      CALL ORD_SORT(VALUES)
      PRINT '(I0)', SUM(VALUES)
      IF (DEBUG) WRITE(0,'(A)') 'DEBUG ON'
      END
""")
        (self.root / "examples").mkdir()
        (self.root / "examples/day01-01.txt").write_text("unused input\n")
        (self.root / "examples/day01-01.expected").write_text("83\n")
        env = dict(os.environ, FC=COMPILER)
        for flags in [[], ["--release"], ["--debug"]]:
            result = subprocess.run([sys.executable, "-B", str(self.root / "aoc.py"),
                                     "run", "1", "--example", *flags],
                                    cwd=self.temporary.name, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "83\n")
            self.assertEqual("DEBUG ON" in result.stderr, "--debug" in flags)
            if os.name == "nt":
                time.sleep(0.2)
        result = subprocess.run([sys.executable, "-B", str(self.root / "aoc.py"), "test", "1"],
                                cwd=self.temporary.name, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Part 1: 1 passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
