"""Interactive example collection with isolated files and simulated console reads."""

import contextlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("add_example_runner", Path(__file__).resolve().parents[1] / "aoc.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class ConsoleInput(io.StringIO):
    def isatty(self):
        return True


class AddExampleChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="aoc add example ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.root_patch = patch.object(runner, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.output = io.StringIO()
        self.output_patch = contextlib.redirect_stdout(self.output)
        self.output_patch.__enter__()
        self.addCleanup(self.output_patch.__exit__, None, None, None)

    def collect(self, content, answers, day=2):
        with patch.object(runner.sys, "stdin", ConsoleInput(content)), \
                patch("builtins.input", side_effect=answers):
            runner.add_example(day)

    def test_multiline_paste_preserves_leading_adjacent_and_trailing_blank_lines(self):
        content = "\n  first  \n\n\nlast\n\n"
        self.collect(content, ["123", "456"])
        folder = self.root / "examples"
        self.assertEqual((folder / "day02-01.txt").read_bytes(), content.encode("utf-8"))
        self.assertEqual((folder / "day02-01.expected").read_bytes(), b"123\n456\n")

    def test_blank_answers_keep_their_part_positions(self):
        self.collect("example\n", ["", "456"])
        self.collect("example\n", ["123", ""])
        self.collect("example\n", ["", ""])
        folder = self.root / "examples"
        self.assertEqual((folder / "day02-01.expected").read_bytes(), b"\n456\n")
        self.assertEqual(runner.read_expected(folder / "day02-01.expected"), [None, "456"])
        self.assertEqual(runner.read_expected(folder / "day02-02.expected"), ["123", None])
        self.assertEqual(runner.read_expected(folder / "day02-03.expected"), [None, None])

    def test_fills_lowest_gap_and_reserves_orphans_and_unpadded_numbers(self):
        folder = self.root / "examples"
        folder.mkdir()
        originals = {"day02.txt": b"default", "day02.expected": b"default answer",
                     "day02-1.txt": b"one", "day02-02.expected": b"two orphan",
                     "day02-4.txt": b"four", "day02-small.txt": b"named",
                     "day03-03.txt": b"another day"}
        for name, content in originals.items():
            (folder / name).write_bytes(content)
        self.collect("new\n", ["", ""])
        self.assertEqual((folder / "day02-03.txt").read_bytes(), b"new\n")
        self.assertTrue((folder / "day02-03.expected").is_file())
        for name, content in originals.items():
            self.assertEqual((folder / name).read_bytes(), content)

    def test_empty_input_and_text_without_final_newline_are_preserved(self):
        self.collect("", ["0", ""])
        self.collect("no final newline", ["1", ""])
        folder = self.root / "examples"
        self.assertEqual((folder / "day02-01.txt").read_bytes(), b"")
        self.assertEqual((folder / "day02-02.txt").read_bytes(), b"no final newline")

    def test_incomplete_or_cancelled_answer_prompts_create_nothing(self):
        for error in [EOFError(), KeyboardInterrupt()]:
            with self.subTest(error=type(error).__name__), \
                    patch.object(runner.sys, "stdin", ConsoleInput("example\n")), \
                    patch("builtins.input", side_effect=["123", error]):
                with self.assertRaises(runner.AocError):
                    runner.add_example(2)
            self.assertFalse((self.root / "examples").exists())

    def test_noninteractive_input_is_rejected_without_files(self):
        with patch.object(runner.sys, "stdin", io.StringIO("example\n")):
            with self.assertRaisesRegex(runner.AocError, "interactive terminal"):
                runner.add_example(2)
        self.assertFalse((self.root / "examples").exists())

    def test_failure_to_create_expected_file_rolls_back_new_input(self):
        original_open = Path.open

        def fail_expected(path, *args, **kwargs):
            if path.suffix == ".expected" and args and args[0] == "x":
                raise PermissionError("simulated write error")
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", fail_expected):
            with self.assertRaises(PermissionError):
                self.collect("example\n", ["123", "456"])
        self.assertEqual(list((self.root / "examples").iterdir()), [])

    def test_command_dispatch_and_numeric_day_validation(self):
        with patch.object(runner, "add_example") as collect:
            self.assertEqual(runner.main(["add_example", "2"]), 0)
            collect.assert_called_once_with(2)
        for day in ["0", "26", "2b"]:
            with self.subTest(day=day), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    runner.main(["add_example", day])
                self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
