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
import time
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
        self.addCleanup(self.cleanup_temporary)
        self.root = Path(self.temporary.name) / "2026"
        shutil.copytree(SOURCE_ROOT, self.root, ignore=shutil.ignore_patterns(
            "build", ".deps", "__pycache__", ".cache", "days", "examples", "inputs", "session.cookie"))
        for folder in ("days", "examples", "inputs"):
            (self.root / folder).mkdir()
        self.root_patch = patch.object(runner, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

    def cleanup_temporary(self):
        # Windows can briefly retain a lock on an executable after it exits.
        for attempt in range(20):
            try:
                self.temporary.cleanup()
                return
            except (PermissionError, NotADirectoryError):
                if os.name != "nt" or attempt == 19:
                    raise
                time.sleep(0.1)

    def command(self, *args, input_text=None):
        result = subprocess.run([sys.executable, str(self.root / "aoc.py"), *args],
                                cwd=self.temporary.name, capture_output=True, text=True, input=input_text)
        if os.name == "nt" and args[0] in ("run", "test"):
            # Let Windows release the image before a following test rebuilds it.
            time.sleep(0.2)
        return result

    def fixture(self):
        (self.root / "days" / "day01.f").write_text(FIXTURE, encoding="utf-8")
        (self.root / "examples" / "day01-01.txt").write_bytes(b"  first\r\n\r\nlast")

    def test_scaffold_is_bare_fixed_form_and_preserves_existing_work(self):
        result = self.command("new", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        source = self.root / "days" / "day02.f"
        code = source.read_text()
        self.assertIn("      PROGRAM DAY02", code)
        self.assertEqual(code.splitlines()[1:3], ["      LOGICAL DEBUG", "      PARAMETER (DEBUG = .FALSE.)"])
        self.assertNotIn("USE ", code.upper())
        self.assertNotIn("CONTAINS", code.upper())
        self.assertTrue(all(len(line) <= 72 for line in code.splitlines()))
        self.assertFalse(list((self.root / "examples").iterdir()))
        source.write_text("keep my work", encoding="utf-8")
        self.command("new", "02")
        self.assertEqual(source.read_text(), "keep my work")

    def test_new_variant_preserves_existing_solution_and_shared_example(self):
        self.fixture()
        original = (self.root / "days" / "day01.f").read_bytes()
        example = (self.root / "examples" / "day01-01.txt").read_bytes()
        result = self.command("new", "1b")
        self.assertEqual(result.returncode, 0, result.stderr)
        variant = self.root / "days" / "day01b.f"
        self.assertEqual(variant.read_text().splitlines()[:3], [
            "      PROGRAM DAY01B", "      LOGICAL DEBUG", "      PARAMETER (DEBUG = .FALSE.)"])
        self.assertEqual((self.root / "days" / "day01.f").read_bytes(), original)
        self.assertEqual((self.root / "examples" / "day01-01.txt").read_bytes(), example)
        self.assertFalse((self.root / "examples" / "day01b.txt").exists())
        variant.write_text("keep variant", encoding="utf-8")
        result = self.command("new", "01B")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(variant.read_text(), "keep variant")

    def test_run_variant_selects_its_source_and_shares_day_inputs(self):
        source = self.debug_fixture()
        original = source.read_bytes()
        variant = source.with_name("day01b.f")
        variant.write_bytes(original.replace(b"      END\r\n", b"      WRITE(*,'(A)') 'variant B'\r\n      END\r\n"))
        custom = Path(self.temporary.name) / "custom input.txt"
        custom.write_text("123\n", encoding="utf-8")
        for flags, data in [((), None), (("--example",), None), (("--input", "custom input.txt"), None),
                            (("--stdin",), "123\n"), (("--example", "--debug", "--release"), None)]:
            result = self.command("run", "1b", *flags, input_text=data)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "123\nvariant B\n")
            self.assertEqual("DEBUG ON" in result.stderr, "--debug" in flags)
        result = self.command("run", "1", "--example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "123\n")
        self.assertEqual(source.read_bytes(), original)
        self.assertTrue((self.root / "build" / "debug" / "day01").is_dir())
        self.assertTrue((self.root / "build" / "debug" / "day01b").is_dir())
        result = self.command("build", "01B", "--release", "--debug")
        self.assertEqual(result.returncode, 0, result.stderr)
        executable = Path(result.stdout.strip())
        self.assertEqual(executable.stem, "day01b")
        self.assertEqual(executable.parent, self.root / "build" / "release" / "day01b")

    def test_variant_example_checks_share_expected_output_and_discover_all_sources(self):
        source = self.debug_fixture()
        source.with_name("day01b.f").write_bytes(source.read_bytes())
        (self.root / "days" / "day01-not-a-solution.f").write_text("not Fortran", encoding="utf-8")
        (self.root / "examples" / "day01-01.expected").write_text("123\n", encoding="utf-8")
        result = self.command("test", "1b")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS day01b, day01-01", result.stdout)
        self.assertIn("1 passed, 0 failed", result.stdout)
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("day01b", result.stdout)
        result = self.command("test")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS day01b, day01-01", result.stdout)
        self.assertIn("2 passed, 0 failed", result.stdout)
        source.unlink()
        result = self.command("test")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 passed, 0 failed", result.stdout)

    def test_missing_variant_does_not_fall_back_to_original(self):
        self.fixture()
        result = self.command("run", "1b", "--example")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No solution 1b", result.stderr)
        self.assertIn("new 1b", result.stderr)
        self.assertFalse((self.root / "build").exists())

    def test_invalid_variant_selectors_are_rejected(self):
        for selector in ["0b", "26b", "1bb", "1-b", "../1b", "1!", ""]:
            with self.subTest(selector=selector):
                result = self.command("build", selector)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        result = self.command("download", "1b")
        self.assertEqual(result.returncode, 2)

    def test_debug_release_stdin_and_raw_stdout(self):
        self.fixture()
        for flags in [("--example",), ("--example", "--release")]:
            result = self.command("run", "1", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "  first\n\nlast\n")
            self.assertIn("Time:", result.stderr)

    def test_run_selects_the_requested_numbered_example_for_a_variant(self):
        self.fixture()
        source = self.root / "days" / "day01.f"
        source.with_name("day01b.f").write_bytes(source.read_bytes())
        (self.root / "examples" / "day01-02.txt").write_text("second example\n", encoding="utf-8")
        result = self.command("run", "1b", "--example", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "second example\n")

    def debug_fixture(self):
        source = self.root / "days" / "day01.f"
        source.write_bytes(b"      PROGRAM DBGCHK\r\n"
                           b"      LOGICAL DEBUG\r\n"
                           b"      PARAMETER (DEBUG = .FALSE.)\r\n"
                           b"      INTEGER N\r\n"
                           b"      READ(*,*) N\r\n"
                           b"      IF (DEBUG) WRITE(0,'(A)') 'DEBUG ON'\r\n"
                           b"      WRITE(*,'(I3)') N\r\n"
                           b"      END\r\n")
        (self.root / "examples" / "day01-01.txt").write_bytes(b"123\n")
        (self.root / "inputs" / "day01.txt").write_bytes(b"123\n")
        return source

    def test_debug_toggle_preserves_source_and_resets_on_next_run(self):
        source = self.debug_fixture()
        original = source.read_bytes()
        for flags, enabled in [((), False), (("--debug",), True), ((), False)]:
            result = self.command("run", "1", "--example", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "123\n")
            self.assertEqual("DEBUG ON" in result.stderr, enabled)
            self.assertEqual(source.read_bytes(), original)
        generated = self.root / "build" / "debug" / "day01" / "day01.f"
        self.assertEqual(generated.read_bytes(), original)

    def test_debug_works_for_personal_input_custom_input_stdin_and_release(self):
        self.debug_fixture()
        custom = Path(self.temporary.name) / "custom input.txt"
        custom.write_text("123\n", encoding="utf-8")
        for flags, data in [((), None), (("--input", "custom input.txt"), None),
                            (("--stdin",), "123\n"), (("--example", "--release"), None)]:
            result = self.command("run", "1", "--debug", *flags, input_text=data)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "123\n")
            self.assertIn("DEBUG ON", result.stderr)

    def test_stored_true_default_is_overridden_and_header_case_is_accepted(self):
        source = self.debug_fixture()
        original = source.read_bytes().replace(b"LOGICAL DEBUG", b"logical debug").replace(
            b"PARAMETER (DEBUG = .FALSE.)", b"parameter(debug=.TRUE.) ! user comment")
        source.write_bytes(original)
        result = self.command("run", "1", "--example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("DEBUG ON", result.stderr)
        result = self.command("run", "1", "--example", "--debug")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DEBUG ON", result.stderr)
        self.assertEqual(source.read_bytes(), original)

    def test_combined_debug_declaration_toggles_and_preserves_source(self):
        for declaration in [b"      logical, parameter :: debug = .false. ! keep\r\n",
                            b"         LOGICAL , PARAMETER::DEBUG=.TRUE.\r\n"]:
            with self.subTest(declaration=declaration):
                source = self.debug_fixture()
                original = source.read_bytes().replace(
                    b"      LOGICAL DEBUG\r\n      PARAMETER (DEBUG = .FALSE.)\r\n", declaration)
                source.write_bytes(original)
                stored = b".false." if b".false." in declaration else b".TRUE."
                for flags, enabled in [((), False), (("--debug",), True), ((), False),
                                       (("--debug", "--release"), True)]:
                    result = self.command("run", "1", "--example", *flags)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "123\n")
                    self.assertEqual("DEBUG ON" in result.stderr, enabled)
                    self.assertEqual(source.read_bytes(), original)
                    mode = "release" if "--release" in flags else "debug"
                    generated = self.root / "build" / mode / "day01" / "day01.f"
                    value = b".TRUE." if enabled else b".FALSE."
                    self.assertEqual(generated.read_bytes(), original.replace(stored, value, 1))

    def test_combined_and_separate_debug_parameters_share_the_flag(self):
        source = self.debug_fixture()
        original = source.read_bytes().replace(
            b"      LOGICAL DEBUG\r\n      PARAMETER (DEBUG = .FALSE.)\r\n",
            b"      logical, parameter :: debug = .true.\r\n")
        original = original.replace(b"      READ(*,*) N", b"      CALL REPORT\r\n      READ(*,*) N")
        original += (b"\r\n      SUBROUTINE REPORT\r\n"
                     b"      LOGICAL DEBUG\r\n"
                     b"      PARAMETER (DEBUG = .FALSE.)\r\n"
                     b"      IF (DEBUG) WRITE(0,'(A)') 'SUB DEBUG ON'\r\n"
                     b"      END\r\n")
        source.write_bytes(original)
        for flags, enabled in [(("--debug",), True), ((), False)]:
            result = self.command("run", "1", "--example", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "123\n")
            self.assertEqual(result.stderr.count("DEBUG ON"), 2 if enabled else 0)
            self.assertEqual(source.read_bytes(), original)

    def test_combined_debug_matching_ignores_comments_and_quoted_text(self):
        source = self.root / "days" / "day01.f"
        original = (b"      program test\r\n"
                    b"C     logical, parameter :: debug = .false.\r\n"
                    b"      ! logical, parameter :: debug = .false.\r\n"
                    b"      logical, parameter :: debug = .false. ! preserve\r\n"
                    b"      character*36 text\r\n"
                    b"      data text /'logical, parameter :: debug = .false.'/\r\n"
                    b"      end\r\n")
        source.write_bytes(original)
        folder = self.root / "generated"
        folder.mkdir()
        generated = runner.configured_source(source, folder, True)
        self.assertEqual(generated.read_bytes(), original.replace(
            b"      logical, parameter :: debug = .false. ! preserve",
            b"      logical, parameter :: debug = .TRUE. ! preserve"))
        self.assertEqual(source.read_bytes(), original)
        for commented in [b"C     ", b"      ! "]:
            source.write_bytes(commented + b"logical, parameter :: debug = .false.\n")
            with self.assertRaisesRegex(runner.AocError, "LOGICAL, PARAMETER"):
                runner.configured_source(source, folder, True)

    def test_debug_requires_conventional_header_and_build_supports_flag(self):
        self.fixture()
        result = self.command("build", "1", "--debug")
        self.assertEqual(result.returncode, 1)
        self.assertIn("LOGICAL DEBUG", result.stderr)
        self.assertIn("PARAMETER (DEBUG", result.stderr)
        self.debug_fixture()
        result = self.command("build", "1", "--debug")
        self.assertEqual(result.returncode, 0, result.stderr)
        executable = result.stdout.strip()
        executed = subprocess.run([executable], input="123\n", capture_output=True, text=True)
        self.assertEqual(executed.returncode, 0, executed.stderr)
        self.assertIn("DEBUG ON", executed.stderr)

    def test_debug_declarations_can_move_and_be_separated_in_a_variant(self):
        source = self.debug_fixture()
        original = source.read_bytes().replace(
            b"      PROGRAM DBGCHK\r\n      LOGICAL DEBUG\r\n",
            b"C     A comment before the program.\r\n"
            b"      PROGRAM DBGCHK\r\n"
            b"      INTEGER LIMIT\r\n"
            b"      PARAMETER (LIMIT = 999)\r\n"
            b"C     PARAMETER (DEBUG = .FALSE.)\r\n"
            b"      LOGICAL DEBUG\r\n"
            b"\r\nC     A comment between the declarations.\r\n")
        original = original.replace(b"      INTEGER N\r\n", b"      INTEGER N\r\n"
                                    b"      CHARACTER*28 TEXT\r\n"
                                    b"      DATA TEXT /'PARAMETER (DEBUG = .FALSE.)'/\r\n")
        variant = source.with_name("day01b.f")
        variant.write_bytes(original)
        for flags, enabled in [([], False), (["--debug"], True), ([], False)]:
            result = self.command("run", "1b", "--example", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "123\n")
            self.assertEqual("DEBUG ON" in result.stderr, enabled)
            self.assertEqual(variant.read_bytes(), original)
            expected = original.replace(b"      PARAMETER (DEBUG = .FALSE.)\r\n",
                                        b"      PARAMETER (DEBUG = .TRUE.)\r\n") if enabled else original
            generated = self.root / "build" / "debug" / "day01b" / "day01b.f"
            self.assertEqual(generated.read_bytes(), expected)

    def test_debug_parameters_in_subroutines_follow_the_same_flag(self):
        source = self.debug_fixture()
        original = source.read_bytes().replace(b"      READ(*,*) N", b"      CALL REPORT\r\n      READ(*,*) N")
        original += (b"\r\n      SUBROUTINE REPORT\r\n"
                     b"      LOGICAL DEBUG\r\n"
                     b"      PARAMETER (DEBUG = .FALSE.)\r\n"
                     b"      IF (DEBUG) WRITE(0,'(A)') 'SUB DEBUG ON'\r\n"
                     b"      END\r\n")
        source.write_bytes(original)
        for flags, enabled in [(["--debug"], True), ([], False)]:
            result = self.command("run", "1", "--example", *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "123\n")
            self.assertEqual("SUB DEBUG ON" in result.stderr, enabled)
            self.assertEqual(result.stderr.count("DEBUG ON"), 2 if enabled else 0)
            self.assertEqual(source.read_bytes(), original)

    def test_debug_does_not_match_a_commented_parameter(self):
        source = self.debug_fixture()
        source.write_bytes(source.read_bytes().replace(b"      PARAMETER", b"C     PARAMETER"))
        result = self.command("build", "1", "--debug")
        self.assertEqual(result.returncode, 1)
        self.assertIn("requires standalone", result.stderr)

    def test_debug_copy_preserves_relative_fortran_includes(self):
        source = self.debug_fixture()
        source.write_bytes(source.read_bytes().replace(b"      INTEGER N", b"      INCLUDE 'value.inc'"))
        (source.parent / "value.inc").write_text("      INTEGER N\n", encoding="utf-8")
        result = self.command("run", "1", "--example", "--debug")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "123\n")
        self.assertIn("DEBUG ON", result.stderr)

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

    def test_expected_answers_compare_each_part_and_preserve_spacing(self):
        self.fixture()
        (self.root / "examples" / "day01-01.txt").write_text("  first\nsecond\n", encoding="utf-8")
        expected = self.root / "examples" / "day01-01.expected"
        expected.write_text("  first\nsecond\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Part 1: 1 passed, 0 failed, 0 skipped", result.stdout)
        self.assertIn("Part 2: 1 passed, 0 failed, 0 skipped", result.stdout)
        expected.write_text("first\nsecond\n", encoding="utf-8")
        result = self.command("test")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Part 1: 0 passed, 1 failed, 0 skipped", result.stdout)
        self.assertIn("Part 2: 1 passed, 0 failed, 0 skipped", result.stdout)

    def test_empty_expectations_run_and_print_answers_as_skipped(self):
        self.answer_fixture("123", "456")
        (self.root / "examples" / "day01-01.expected").write_text("", encoding="utf-8")
        (self.root / "examples" / "day01-02.txt").write_text("anything", encoding="utf-8")
        (self.root / "examples" / "day01-02.expected").write_text(" \n\t\n", encoding="utf-8")
        result = self.command("test")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Part 1: 0 passed, 0 failed, 2 skipped", result.stdout)
        self.assertIn("Part 2: 0 passed, 0 failed, 2 skipped", result.stdout)
        self.assertIn("No example checks ran", result.stdout)
        for example in ["day01-01", "day01-02"]:
            self.assertIn(f"SKIP day01, {example}, part 1: '123' (no expected answer)", result.stdout)
            self.assertIn(f"SKIP day01, {example}, part 2: '456' (no expected answer)", result.stdout)

    def answer_fixture(self, *lines):
        statements = ["      PROGRAM ANSCHK"]
        for line in lines:
            if line:
                escaped = line.replace("'", "''")
                statements.append(f"      WRITE(*,'(A)') '{escaped}'")
            else:
                statements.append("      WRITE(*,'()')")
        statements.append("      END")
        source = self.root / "days" / "day01.f"
        source.write_text("\n".join(statements) + "\n", encoding="utf-8")
        (self.root / "examples" / "day01-01.txt").write_text("fixture input\n", encoding="utf-8")
        return source

    def test_missing_part_two_does_not_hide_part_one_pass(self):
        self.answer_fixture("186276")
        (self.root / "examples" / "day01-01.expected").write_text("186276\n193050\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("PASS day01, day01-01, part 1", result.stdout)
        self.assertIn("FAIL day01, day01-01, part 2", result.stdout)
        self.assertIn("got <missing output>", result.stdout)
        self.assertIn("Part 1: 1 passed, 0 failed, 0 skipped", result.stdout)
        self.assertIn("Part 2: 0 passed, 1 failed, 0 skipped", result.stdout)

    def test_parts_without_expectations_print_answers_and_are_skipped(self):
        self.answer_fixture("123", "456")
        expected = self.root / "examples" / "day01-01.expected"
        for content, first, second in [
                ("123\n", "1 passed, 0 failed, 0 skipped", "0 passed, 0 failed, 1 skipped"),
                ("\n456\n", "0 passed, 0 failed, 1 skipped", "1 passed, 0 failed, 0 skipped")]:
            with self.subTest(expected=content):
                expected.write_text(content, encoding="utf-8")
                result = self.command("test", "1")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"Part 1: {first}", result.stdout)
                self.assertIn(f"Part 2: {second}", result.stdout)
                part, answer = (2, "456") if content == "123\n" else (1, "123")
                self.assertIn(f"SKIP day01, day01-01, part {part}: {answer!r} (no expected answer)", result.stdout)

    def test_single_output_is_always_part_one_and_blank_lines_keep_positions(self):
        expected = self.root / "examples" / "day01-01.expected"
        expected.write_text("\n456\n", encoding="utf-8")
        self.answer_fixture("456")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Part 1: 0 passed, 0 failed, 1 skipped", result.stdout)
        self.assertIn("SKIP day01, day01-01, part 1: '456' (no expected answer)", result.stdout)
        self.assertIn("Part 2: 0 passed, 1 failed, 0 skipped", result.stdout)
        self.answer_fixture("", "456")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SKIP day01, day01-01, part 1: '' (no expected answer)", result.stdout)
        self.assertIn("Part 2: 1 passed, 0 failed, 0 skipped", result.stdout)

    def test_absent_unchecked_output_does_not_invent_an_answer(self):
        self.answer_fixture("123")
        (self.root / "examples" / "day01-01.expected").write_text("123\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SKIP day01, day01-01, part 2: no expected answer\n", result.stdout)

    def test_runtime_error_without_expectations_still_fails_with_other_passing_cases(self):
        source = self.answer_fixture("123")
        source.write_text("      PROGRAM ERROR\n      INTEGER N\n      READ(*,*) N\n      PRINT '(I0)', N\n      IF (N.EQ.456) STOP 7\n      END\n", encoding="utf-8")
        (self.root / "examples" / "day01-01.txt").write_text("123\n", encoding="utf-8")
        (self.root / "examples" / "day01-01.expected").write_text("123\n", encoding="utf-8")
        (self.root / "examples" / "day01-02.txt").write_text("456\n", encoding="utf-8")
        (self.root / "examples" / "day01-02.expected").write_text("\n\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("PASS day01, day01-01, part 1", result.stdout)
        self.assertIn("FAIL day01, day01-02: exit 7", result.stdout)
        self.assertIn("SKIP day01, day01-02, part 1: '456' (no expected answer)", result.stdout)
        self.assertIn("STOP 7", result.stderr)

    def test_part_totals_span_multiple_examples_and_partial_variants(self):
        source = self.answer_fixture("123", "456")
        original = source.read_bytes()
        self.answer_fixture("123")
        source.with_name("day01b.f").write_bytes(source.read_bytes())
        source.write_bytes(original)
        (self.root / "examples" / "day01-01.expected").write_text("123\n456\n", encoding="utf-8")
        (self.root / "examples" / "day01-02.expected").write_text("123\n", encoding="utf-8")
        (self.root / "examples" / "day01-02.txt").write_text("fixture input\n", encoding="utf-8")
        result = self.command("test")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Part 1: 4 passed, 0 failed, 0 skipped", result.stdout)
        self.assertIn("Part 2: 1 passed, 1 failed, 2 skipped", result.stdout)
        self.assertIn("PASS day01b, day01-01, part 1", result.stdout)
        self.assertIn("FAIL day01b, day01-01, part 2", result.stdout)
        self.assertEqual(source.read_bytes(), original)

    def test_expected_files_have_at_most_two_lines(self):
        self.answer_fixture("123", "456")
        (self.root / "examples" / "day01-01.expected").write_text("123\n456\n789\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("day01-01.expected: expected at most two lines", result.stderr)

    def test_runtime_errors_fail_only_parts_with_expectations(self):
        source = self.answer_fixture("123")
        source.write_text(source.read_text().replace("      END", "      STOP 7\n      END"), encoding="utf-8")
        (self.root / "examples" / "day01-01.expected").write_text("123\n", encoding="utf-8")
        result = self.command("test", "1")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Part 1: 0 passed, 1 failed, 0 skipped", result.stdout)
        self.assertIn("Part 2: 0 passed, 0 failed, 1 skipped", result.stdout)
        self.assertIn("STOP 7", result.stderr)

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
