"""Offline runner checks. Fixtures stay in temporary folders, outside the solutions."""

import contextlib
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE_ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("aoc_runner", SOURCE_ROOT / "aoc.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

# This is a runner fixture, never a generated day or a parser for the learner.
FIXTURE = """      PROGRAM IOCHK
      CHARACTER*80 LINE
      INTEGER I, J, NARG
      NARG=IARGC()
      IF (NARG.NE.0) STOP 8
      DO 10 I=1,3
      READ(*,'(A)',END=20) LINE
      J=LEN(LINE)
    5 IF (J.GT.0) THEN
         IF (LINE(J:J).EQ.' ') THEN
            J=J-1
            GO TO 5
         END IF
      END IF
      IF (J.EQ.0) THEN
         WRITE(*,'()')
      ELSE
         WRITE(*,'(A)') LINE(:J)
      END IF
   10 CONTINUE
   20 CONTINUE
      END
"""


class RunnerChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="aoc fortran ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "2026"
        shutil.copytree(SOURCE_ROOT, self.root, ignore=shutil.ignore_patterns(
            "build", "__pycache__", ".cache", "days", "examples", "inputs", "session.cookie"))
        for folder in ("days", "examples", "inputs"):
            (self.root / folder).mkdir()
        self.root_patch = patch.object(runner, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

    def command(self, *args, input_text=None):
        return subprocess.run([sys.executable, str(self.root / "aoc.py"), *args],
                              cwd=self.temporary.name, capture_output=True, text=True, input=input_text)

    def fixture(self):
        (self.root / "days" / "day01.f").write_text(FIXTURE, encoding="utf-8")
        (self.root / "examples" / "day01.txt").write_bytes(b"  first\r\n\r\nlast")

    def test_scaffold_is_bare_fixed_form_and_preserves_existing_work(self):
        result = self.command("new", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        source = self.root / "days" / "day02.f"
        code = source.read_text()
        self.assertIn("      PROGRAM DAY02", code)
        self.assertNotIn("USE ", code.upper())
        self.assertNotIn("CONTAINS", code.upper())
        self.assertTrue(all(len(line) <= 72 for line in code.splitlines()))
        source.write_text("keep my work", encoding="utf-8")
        self.command("new", "02")
        self.assertEqual(source.read_text(), "keep my work")

    def test_debug_release_stdin_and_raw_stdout(self):
        self.fixture()
        for flags in [("--example",), ("--example", "--release")]:
            result = self.command("run", "1", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "  first\n\nlast\n")
            self.assertIn("Time:", result.stderr)

    def test_custom_input_and_incoming_stdin(self):
        self.fixture()
        custom = Path(self.temporary.name) / "custom input.txt"
        custom.write_text("alpha\nbeta\n", encoding="utf-8")
        result = self.command("run", "1", "--input", "custom input.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "alpha\nbeta\n")
        result = self.command("run", "1", "--stdin", input_text="piped\ninput\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "piped\ninput\n")

    def test_expected_file_compares_complete_output_including_blank_lines(self):
        self.fixture()
        expected = self.root / "examples" / "day01.expected"
        expected.write_text("  first\n\nlast\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 passed, 0 failed", result.stdout)
        expected.write_text("first\n\nlast\n", encoding="utf-8")
        result = self.command("test")
        self.assertEqual(result.returncode, 1)
        self.assertIn("0 passed, 1 failed", result.stdout)

    def test_empty_output_and_multiple_cases_are_supported(self):
        self.fixture()
        (self.root / "days" / "day01.f").write_text("      PROGRAM EMPTY\n      END\n", encoding="utf-8")
        (self.root / "examples" / "day01.expected").write_text("", encoding="utf-8")
        (self.root / "examples" / "day01-second.txt").write_text("anything", encoding="utf-8")
        (self.root / "examples" / "day01-second.expected").write_text("", encoding="utf-8")
        result = self.command("test")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2 passed, 0 failed", result.stdout)

    def test_missing_inputs_no_tests_and_removed_part_option(self):
        result = self.command("run", "25")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Input not found", result.stderr)
        result = self.command("test", "25")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No example checks ran", result.stdout)
        self.assertEqual(self.command("new", "0").returncode, 2)
        self.assertEqual(self.command("run", "1", "--part", "1").returncode, 2)

    def test_compiler_runtime_and_undeclared_variable_failures_propagate(self):
        self.fixture()
        source = self.root / "days" / "day01.f"
        source.write_text("invalid fortran\n", encoding="utf-8")
        result = self.command("run", "1", "--example")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Compilation failed", result.stderr)
        source.write_text("      PROGRAM BROKEN\n      STOP 7\n      END\n", encoding="utf-8")
        result = self.command("run", "1", "--example")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("STOP 7", result.stderr)
        source.write_text("      PROGRAM BADVAR\n      TYPO=1\n      END\n", encoding="utf-8")
        self.assertEqual(self.command("build", "1").returncode, 1)

    def test_fixed_form_label_continuation_and_64_bit_legacy_extension(self):
        self.fixture()
        source = self.root / "days" / "day01.f"
        source.write_text("""      PROGRAM BIGINT
      INTEGER*8 N
      N=50000
      N=N*100000
      WRITE(*,100) 'large ',
     *             N
  100 FORMAT(A,I10)
      END
""", encoding="utf-8")
        result = self.command("run", "1", "--example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "large 5000000000\n")

    def test_fixed_form_truncation_is_reported(self):
        source = self.root / "days" / "day01.f"
        source.write_text("      PROGRAM LONG\n      WRITE(*,*) '" + "x" * 75 + "'\n      END\n", encoding="utf-8")
        result = self.command("build", "1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("truncated", result.stderr.lower())

    def test_download_cache_and_response_validation(self):
        target = self.root / "inputs" / "day01.txt"
        target.write_bytes(b"cached\n")
        with patch.object(runner.urllib.request, "urlopen") as request, contextlib.redirect_stdout(io.StringIO()):
            runner.download(1)
            request.assert_not_called()
        target.unlink()
        with patch.dict(os.environ, {"AOC_SESSION": "fake-cookie"}):
            response = io.BytesIO(b"1 2 3\n")
            response.headers = {"Content-Type": "text/plain; charset=utf-8"}
            with patch.object(runner.urllib.request, "urlopen", return_value=response), contextlib.redirect_stdout(io.StringIO()):
                runner.download(1)
            self.assertEqual(target.read_bytes(), b"1 2 3\n")
            target.unlink()
            response = io.BytesIO(b"<html>Log in</html>")
            response.headers = {"Content-Type": "text/html"}
            with patch.object(runner.urllib.request, "urlopen", return_value=response):
                with self.assertRaises(runner.AocError):
                    runner.download(1)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
