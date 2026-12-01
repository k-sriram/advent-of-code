"""Offline integration checks for the command runner; these do not solve a puzzle."""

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

    def command(self, *args):
        return subprocess.run([sys.executable, str(self.root / "aoc.py"), *args],
                              cwd=self.temporary.name, capture_output=True, text=True)

    def fixture(self):
        template = (self.root / "templates" / "day.f90").read_text(encoding="utf-8")
        fixture = template.replace("@DAY@", "01").replace(
            "answer = 'TODO'", "answer = str(sum(integers(input(1)%text)))", 1)
        fixture = fixture.replace("answer = 'TODO'", "answer = str(size(input))", 1)
        (self.root / "days").mkdir(exist_ok=True)
        (self.root / "examples").mkdir(exist_ok=True)
        (self.root / "days" / "day01.f90").write_text(fixture, encoding="utf-8")
        (self.root / "examples" / "day01.txt").write_text("1 -2 5000000000\nsecond line\n", encoding="utf-8")

    def test_scaffold_preserves_existing_files(self):
        result = self.command("new", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        source = self.root / "days" / "day02.f90"
        self.assertIn("program day02", source.read_text())
        source.write_text("keep my work", encoding="utf-8")
        self.command("new", "02")
        self.assertEqual(source.read_text(), "keep my work")

    def test_debug_release_custom_input_and_part_selection(self):
        self.fixture()
        for flags in [("--example",), ("--example", "--release")]:
            result = self.command("run", "1", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), ["Part 1: 4999999999", "Part 2: 2"])
        custom = Path(self.temporary.name) / "custom input.txt"
        custom.write_text("10 20", encoding="utf-8")
        result = self.command("run", "1", "--input", "custom input.txt", "--part", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "Part 1: 30")

    def test_expected_answers_and_failure_exit(self):
        self.fixture()
        expected = self.root / "examples" / "day01.expected"
        expected.write_text("4999999999\n2\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2 passed, 0 failed", result.stdout)
        expected.write_text("wrong\n2\n", encoding="utf-8")
        result = self.command("test")
        self.assertEqual(result.returncode, 1)
        self.assertIn("1 passed, 1 failed", result.stdout)

    def test_part_two_example_does_not_run_part_one(self):
        self.fixture()
        source = self.root / "days" / "day01.f90"
        source.write_text(source.read_text().replace(
            "answer = str(sum(integers(input(1)%text)))", "error stop 'part one must not run'"), encoding="utf-8")
        (self.root / "examples" / "day01.expected").write_text("?\n2\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 passed, 0 failed", result.stdout)

    def test_missing_inputs_and_no_tests_are_failures(self):
        result = self.command("run", "25")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Input not found", result.stderr)
        result = self.command("test", "25")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No example checks ran", result.stdout)
        result = self.command("new", "0")
        self.assertEqual(result.returncode, 2)

    def test_compiler_and_runtime_failures_propagate(self):
        self.fixture()
        source = self.root / "days" / "day01.f90"
        source.write_text("invalid fortran\n", encoding="utf-8")
        result = self.command("run", "1", "--example")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Compilation failed", result.stderr)
        source.write_text("program broken\nerror stop 7\nend program\n", encoding="utf-8")
        result = self.command("run", "1", "--example")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ERROR STOP 7", result.stderr)

    def test_download_cache_and_response_validation(self):
        target = self.root / "inputs" / "day01.txt"
        target.parent.mkdir(exist_ok=True)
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
