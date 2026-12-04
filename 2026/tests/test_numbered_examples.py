"""Numbered example discovery and the manual-only example workflow."""

import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("numbered_runner", Path(__file__).resolve().parents[1] / "aoc.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class NumberedExampleChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="aoc numbered examples ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "examples").mkdir()
        root_patch = patch.object(runner, "ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)

    def test_cases_are_numbered_and_sorted_numerically(self):
        for name in ["day01-10.txt", "day01-02.expected", "day01-01.txt", "day01-01.expected",
                     "day01-100.txt", "day01.txt", "day01.expected", "day01-small.expected",
                     "day01-1.txt", "day01-00.txt", "day01-001.txt", "day02-03.txt"]:
            (self.root / "examples" / name).touch()
        self.assertEqual([p.name for p in runner.example_cases(1)],
                         ["day01-01", "day01-02", "day01-10", "day01-100"])

    def test_run_defaults_to_first_example_and_accepts_a_number(self):
        for argv, number in [(["run", "1", "--example"], 1),
                             (["run", "1b", "--example", "2", "--debug"], 2),
                             (["run", "1", "-e", "100"], 100),
                             (["run", "1"], None)]:
            with self.subTest(argv=argv), patch.object(runner, "run_day", return_value=0) as run:
                self.assertEqual(runner.main(argv), 0)
                self.assertEqual(run.call_args.args[0].example, number)
        for number in ["0", "-1", "abc", "../2"]:
            with self.subTest(number=number), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    runner.main(["run", "1", "--example", number])
                self.assertEqual(error.exception.code, 2)

    def test_missing_example_has_manual_instructions_and_never_fetches(self):
        output = io.StringIO()
        with patch.object(runner.urllib.request, "urlopen") as fetch, \
                patch.object(runner, "build") as build, contextlib.redirect_stderr(output):
            status = runner.main(["run", "1", "--example", "2"])
        self.assertEqual(status, 1)
        self.assertIn("day01-02.txt", output.getvalue())
        self.assertIn("add_example 1", output.getvalue())
        fetch.assert_not_called()
        build.assert_not_called()
        self.assertEqual(list((self.root / "examples").iterdir()), [])

    def test_old_download_and_selection_commands_are_removed(self):
        for argv in [["examples", "1"], ["examples", "1", "--select", "1"],
                     ["run", "1", "--example", "--select", "1"]]:
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    runner.main(argv)
                self.assertEqual(error.exception.code, 2)
        self.assertFalse(hasattr(runner, "ExampleParser"))
        self.assertFalse(hasattr(runner, "download_examples"))

    def test_input_without_an_expected_file_still_displays_answers(self):
        (self.root / "examples" / "day01-01.txt").write_text("input\n", encoding="utf-8")
        output = io.StringIO()
        result = subprocess.CompletedProcess([], 0, "123\n456\n", "")
        with patch.object(runner, "build", return_value=Path("fixture.exe")), \
                patch.object(runner.subprocess, "run", return_value=result), contextlib.redirect_stdout(output):
            status = runner.test_examples("01")
        self.assertEqual(status, 1)  # No expected answers were checked.
        self.assertIn("part 1: '123' (no expected answer)", output.getvalue())
        self.assertIn("part 2: '456' (no expected answer)", output.getvalue())
        self.assertIn("Total: 0 passed, 0 failed, 2 skipped (1 example cases)", output.getvalue())

    def test_expected_file_without_its_input_is_an_error(self):
        (self.root / "examples" / "day01-02.expected").write_text("123\n", encoding="utf-8")
        with patch.object(runner, "build") as build:
            with self.assertRaisesRegex(runner.AocError, "Missing example input.*day01-02.txt"):
                runner.test_examples("01")
        build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
