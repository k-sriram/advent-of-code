#!/usr/bin/env python3
"""Small, dependency-free command runner for Fortran Advent of Code solutions."""

import argparse
from contextlib import redirect_stdout
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
YEAR = 2026


class AocError(Exception):
    pass


def day_number(value):
    try:
        day = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("day must be an integer") from None
    if not 1 <= day <= 25:
        raise argparse.ArgumentTypeError("day must be between 1 and 25")
    return day


def solution_id(value):
    match = re.fullmatch(r"([0-9]{1,2})([a-z]?)", value.lower())
    if not match:
        raise argparse.ArgumentTypeError("use a day with an optional single-letter suffix, e.g. 1 or 1b")
    return f"{day_number(match[1]):02}{match[2]}"


def create_day(solution):
    source = ROOT / "days" / f"day{solution}.f"
    example = ROOT / "examples" / f"day{solution[:2]}.txt"
    source.parent.mkdir(parents=True, exist_ok=True)
    example.parent.mkdir(parents=True, exist_ok=True)
    template = (ROOT / "templates" / "day.f").read_text(encoding="utf-8")
    for path, content in [(source, template.replace("@DAY@", solution.upper())), (example, "")]:
        if path.exists():
            print(f"Kept {path.relative_to(ROOT)}")
        else:
            path.write_text(content, encoding="utf-8")
            print(f"Created {path.relative_to(ROOT)}")
    print(f"Run: python aoc.py run {solution.lstrip('0')} --example")


def add_example(day):
    if not sys.stdin.isatty():
        raise AocError("add_example needs an interactive terminal to read the pasted input and then prompt for answers.")
    finish = "Ctrl+Z, then Enter on a new line" if os.name == "nt" else "Ctrl+D on an empty line"
    print(f"Paste the example input, including any blank lines. Finish with {finish}.", flush=True)
    try:
        content = sys.stdin.read()
        part1 = input("Part 1 answer (blank = no expectation): ")
        part2 = input("Part 2 answer (blank = no expectation): ")
    except EOFError:
        raise AocError("Input ended before both answers were entered; no example was saved.") from None
    except KeyboardInterrupt:
        raise AocError("Cancelled; no example was saved.") from None

    folder = ROOT / "examples"
    folder.mkdir(parents=True, exist_ok=True)
    occupied = set()
    for path in folder.iterdir():
        match = re.fullmatch(rf"day{day:02}-([0-9]+)\.(?:txt|expected)", path.name, re.I)
        if match:
            occupied.add(int(match[1]))
    number = 1
    while number in occupied:
        number += 1
    stem = f"day{day:02}-{number:02}"
    input_path = folder / (stem + ".txt")
    expected_path = folder / (stem + ".expected")
    created = []
    try:
        for path, text in [(input_path, content), (expected_path, f"{part1}\n{part2}\n")]:
            with path.open("x", encoding="utf-8", newline="") as stream:
                created.append(path)
                stream.write(text)
    except OSError:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    print(f"Created {input_path.relative_to(ROOT)}")
    print(f"Created {expected_path.relative_to(ROOT)}")
    print(f"Check: python aoc.py test {day}")


def compiler_command():
    # FC is a compiler executable or path, not a shell command.
    compiler = os.environ.get("FC", "gfortran")
    found = shutil.which(compiler)
    if found is None:
        raise AocError(f"Cannot find {compiler!r}. Put gfortran on PATH or set FC to its path.")
    return found


def build(solution, release=False, debug=False):
    source = ROOT / "days" / f"day{solution}.f"
    if not source.is_file():
        raise AocError(f"No solution {solution.lstrip('0')} yet. Run: python aoc.py new {solution.lstrip('0')}")
    return compile_program(source, f"day{solution}", release, debug)


def configured_source(source, folder, debug):
    """Set the DEBUG parameter in a build copy, preserving the editable source."""
    lines = source.read_bytes().splitlines(keepends=True)
    declaration = False
    parameters = []
    for index, line in enumerate(lines):
        if re.fullmatch(rb" {6}LOGICAL[ \t]+DEBUG[ \t]*(?:!.*)?\r?\n?", line, re.I):
            declaration = True
        match = re.fullmatch(
            rb"( {6}PARAMETER[ \t]*\([ \t]*DEBUG[ \t]*=[ \t]*)(\.(?:TRUE|FALSE)\.)([ \t]*\)[ \t]*(?:!.*)?\r?\n?)",
            line, re.I)
        if match:
            parameters.append((index, match))
    if not declaration or not parameters:
        if debug:
            raise AocError(f"{source.name}: --debug requires standalone 'LOGICAL DEBUG' "
                           "and 'PARAMETER (DEBUG = .FALSE.)' declarations in fixed form.")
        return source
    value = b".TRUE." if debug else b".FALSE."
    for index, match in parameters:
        lines[index] = match[1] + value + match[3]
    generated = folder / source.name
    generated.write_bytes(b"".join(lines))
    return generated


def compile_program(source, name, release=False, debug=False):
    folder = ROOT / "build" / ("release" if release else "debug") / name
    folder.mkdir(parents=True, exist_ok=True)
    executable = folder / (name + (".exe" if os.name == "nt" else ""))
    flags = ["-std=legacy", "-ffixed-form", "-ffixed-line-length-72",
             "-Wall", "-Wextra", "-Werror=line-truncation", "-fimplicit-none"]
    flags += ["-O3"] if release else [
        "-g", "-O0", "-fcheck=all", "-fbacktrace", "-ffpe-trap=invalid,zero,overflow", "-ftrapv"
    ]
    compile_source = configured_source(source, folder, debug)
    command = [compiler_command(), *flags, "-I", str(source.parent), str(compile_source), "-o", str(executable)]
    # Always rebuild so source and flag changes cannot leave a stale executable.
    result = subprocess.run(command, cwd=folder)
    if result.returncode:
        raise AocError(f"Compilation failed (exit {result.returncode}).")
    return executable


def run_day(args):
    day = int(args.solution[:2])
    # With --stdin the program reads the terminal or the runner's incoming pipe.
    if args.stdin:
        executable = build(args.solution, args.release, args.debug)
        return subprocess.run([str(executable)], cwd=ROOT).returncode
    if args.input:
        input_file = Path(args.input).resolve()
    else:
        folder = "examples" if args.example else "inputs"
        input_file = ROOT / folder / f"day{day:02}.txt"
    if args.example and (not input_file.is_file() or input_file.stat().st_size == 0):
        with redirect_stdout(sys.stderr):
            download_examples(day)
        if not input_file.is_file() or input_file.stat().st_size == 0:
            raise AocError(f"Choose an example block: python aoc.py examples {day} --select N")
    if not input_file.is_file():
        raise AocError(f"Input not found: {input_file}\n"
                       f"Paste your input there or run: python aoc.py download {day}")
    if input_file.stat().st_size == 0:
        raise AocError(f"Input is empty: {input_file}. Paste the puzzle example or input first.")
    executable = build(args.solution, args.release, args.debug)
    start = time.perf_counter()
    with input_file.open("rb") as stream:
        result = subprocess.run([str(executable)], stdin=stream, cwd=ROOT)
    print(f"Time: {time.perf_counter() - start:.3f} s (execution only)", file=sys.stderr)
    return result.returncode


def read_expected(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if len(lines) > 2:
        raise AocError(f"{path.name}: expected at most two lines, one for each part.")
    # Preserve positions and nonblank answers; blank or missing lines mean no check.
    return [line if line.strip() else None for line in lines] + [None] * (2 - len(lines))


def test_examples(solution=None, release=False):
    solutions = [solution] if solution else sorted(
        p.stem[3:] for p in (ROOT / "days").glob("day*.f")
        if re.fullmatch(r"day(?:0[1-9]|1[0-9]|2[0-5])[a-z]?", p.stem))
    stats = [{"passed": 0, "failed": 0, "skipped": 0} for _ in range(2)]
    cases = 0
    runtime_failed = False
    for selected in solutions:
        prefix = f"day{selected[:2]}"
        label = f"day{selected}"
        expected_files = sorted(p for p in (ROOT / "examples").glob(f"{prefix}*.expected")
                                if p.stem == prefix or p.stem.startswith(prefix + "-"))
        if not expected_files:
            print(f"SKIP {label}: no examples/{prefix}.expected yet")
            continue
        executable = None
        for expected_file in expected_files:
            cases += 1
            expected = read_expected(expected_file)
            if executable is None:
                executable = build(selected, release)
            input_file = expected_file.with_suffix(".txt")
            if not input_file.is_file():
                raise AocError(f"Missing example input: {input_file}")
            with input_file.open("rb") as stream:
                result = subprocess.run([str(executable)], stdin=stream, cwd=ROOT,
                                        capture_output=True, text=True)
            actual = result.stdout.splitlines()
            if result.returncode:
                runtime_failed = True
                if not any(answer is not None for answer in expected):
                    print(f"FAIL {label}, {expected_file.stem}: exit {result.returncode}")
                if result.stderr:
                    print(result.stderr, file=sys.stderr, end="")
            for index, answer in enumerate(expected):
                context = f"{label}, {expected_file.stem}, part {index + 1}"
                if answer is None:
                    stats[index]["skipped"] += 1
                    if index < len(actual):
                        print(f"SKIP {context}: {actual[index]!r} (no expected answer)")
                    else:
                        print(f"SKIP {context}: no expected answer")
                elif result.returncode:
                    stats[index]["failed"] += 1
                    print(f"FAIL {context}: exit {result.returncode}")
                elif index >= len(actual):
                    stats[index]["failed"] += 1
                    print(f"FAIL {context}: expected {answer!r}, got <missing output>")
                elif actual[index] == answer:
                    stats[index]["passed"] += 1
                    print(f"PASS {context}: {answer!r}")
                else:
                    stats[index]["failed"] += 1
                    print(f"FAIL {context}: expected {answer!r}, got {actual[index]!r}")
    for part, counts in enumerate(stats, 1):
        print(f"Part {part}: {counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped")
    passed = sum(counts["passed"] for counts in stats)
    failed = sum(counts["failed"] for counts in stats)
    skipped = sum(counts["skipped"] for counts in stats)
    print(f"Total: {passed} passed, {failed} failed, {skipped} skipped ({cases} example cases)")
    if passed + failed == 0:
        print("No example checks ran. Add nonblank part answers to a .expected file alongside its example .txt file.")
        return 1
    return int(failed > 0 or runtime_failed)


def session_cookie(required=True):
    session = os.environ.get("AOC_SESSION", "").strip()
    cookie_file = ROOT / "session.cookie"
    if not session and cookie_file.is_file():
        session = cookie_file.read_text(encoding="utf-8-sig").strip()
    if not session and required:
        raise AocError("Set AOC_SESSION or put the session cookie value in 2026/session.cookie "
                       "(gitignored). You can also paste input into inputs/dayNN.txt.")
    if session.startswith("session=") or any(c.isspace() or c in ";\r\n" for c in session):
        raise AocError("Use only the session cookie value, without 'session=' or other cookies.")
    return session


def fetch(url, require_session=True):
    session = session_cookie(required=require_session)
    headers = {"User-Agent": "github.com/k-sriram/advent-of-code (personal puzzle downloader)"}
    if session:
        headers["Cookie"] = "session=" + session
    request = urllib.request.Request(
        url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read()
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        raise AocError(f"Download failed: HTTP {error.code}. Check your session and the puzzle unlock time.") from None
    except urllib.error.URLError as error:
        raise AocError(f"Download failed: {error.reason}") from None
    return content, content_type


def download(day):
    target = ROOT / "inputs" / f"day{day:02}.txt"
    if target.exists() and target.stat().st_size:
        print(f"Already downloaded: {target}. Using the cached input.")
        return
    content, content_type = fetch(f"https://adventofcode.com/{YEAR}/day/{day}/input")
    if not content.strip() or "text/plain" not in content_type.lower():
        raise AocError("The server did not return puzzle input. Nothing was saved; check your session.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    print(f"Saved {target}")


class ExampleParser(HTMLParser):
    """Extract literal pre/code blocks from puzzle articles, excluding page chrome."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.article_count = 0
        self.part = None
        self.in_pre = False
        self.in_code = False
        self.pieces = []
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        if tag == "article" and "day-desc" in (dict(attrs).get("class") or "").split():
            self.article_count += 1
            self.part = self.article_count
        elif tag == "pre" and self.part is not None:
            self.in_pre = True
        elif tag == "code" and self.in_pre:
            self.in_code = True
            self.pieces = []
        elif tag == "br" and self.in_code:
            self.pieces.append("\n")

    def handle_endtag(self, tag):
        if tag == "code" and self.in_code:
            text = "".join(self.pieces)
            if text.strip():
                self.blocks.append((self.part, text))
            self.in_code = False
        elif tag == "pre":
            self.in_pre = self.in_code = False
        elif tag == "article":
            self.part = None
            self.in_pre = self.in_code = False

    def handle_data(self, data):
        if self.in_code:
            self.pieces.append(data)


def parse_examples(html):
    parser = ExampleParser()
    parser.feed(html)
    parser.close()
    if not parser.article_count:
        raise AocError("The page has no puzzle description. Check the day, unlock time, and session cookie.")
    if not parser.blocks:
        raise AocError("No example code blocks were found in the puzzle description.")
    return parser.blocks


def download_examples(day, select=None, refresh=False):
    if select is not None and select < 1:
        raise AocError("Example block numbers start at 1.")
    cache = ROOT / ".cache" / f"day{day:02}.html"
    if cache.is_file() and not refresh:
        html = cache.read_text(encoding="utf-8")
        blocks = parse_examples(html)
        print(f"Using cached puzzle page for day {day}; --refresh fetches newly unlocked text.")
    else:
        content, content_type = fetch(f"https://adventofcode.com/{YEAR}/day/{day}", require_session=False)
        if "text/html" not in content_type.lower():
            raise AocError("The server did not return a puzzle page. Nothing was saved.")
        html = content.decode("utf-8")
        blocks = parse_examples(html)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(html, encoding="utf-8")
    if select is not None and select > len(blocks):
        raise AocError(f"Only {len(blocks)} example blocks found; choose a number from 1 to {len(blocks)}.")
    folder = ROOT / "examples" / "downloaded" / f"day{day:02}"
    folder.mkdir(parents=True, exist_ok=True)
    for number, (part, text) in enumerate(blocks, 1):
        candidate = folder / f"block{number:02}.txt"
        # Explicit newline handling preserves spaces, blank records, and the final newline.
        candidate.write_text(text, encoding="utf-8", newline="")
        print(f"{number}: part {part}, {len(text.splitlines())} lines -> {candidate.relative_to(ROOT)}")
    target = ROOT / "examples" / f"day{day:02}.txt"
    populated = target.is_file() and target.stat().st_size > 0
    if select is None:
        if populated:
            print(f"Kept {target.relative_to(ROOT)}. Use --select N to choose a different block.")
            return
        if len(blocks) > 1:
            print(f"Several blocks may include inputs or worked diagrams. Inspect them, then run:\n"
                  f"python aoc.py examples {day} --select N")
            return
        select = 1
    text = blocks[select - 1][1]
    changed = populated and target.read_text(encoding="utf-8") != text
    target.write_text(text, encoding="utf-8", newline="")
    print(f"Selected block {select} -> {target.relative_to(ROOT)}")
    if changed and target.with_suffix(".expected").is_file():
        print(f"Example input changed; check {target.with_suffix('.expected').relative_to(ROOT)} answers.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("new", "create a day without overwriting existing work"),
                            ("build", "compile a day"), ("run", "compile and run a day"),
                            ("add_example", "paste a numbered example and enter expected answers"),
                            ("download", "download and cache your personal input"),
                            ("open", "open the puzzle in your browser")]:
        command = commands.add_parser(name, help=help_text)
        if name in ("new", "build", "run"):
            command.add_argument("solution", type=solution_id, help="day and optional variant letter, e.g. 1 or 1b")
        else:
            command.add_argument("day", type=day_number)
        if name in ("build", "run"):
            command.add_argument("--release", action="store_true", help="use -O3 instead of debug checks")
            command.add_argument("--debug", action="store_true", help="set the Fortran DEBUG parameter to .TRUE.")
        if name == "run":
            inputs = command.add_mutually_exclusive_group()
            inputs.add_argument("-e", "--example", action="store_true")
            inputs.add_argument("-i", "--input", help="custom input path, relative to the current directory")
            inputs.add_argument("--stdin", action="store_true", help="read from the terminal or an incoming pipe")
    examples = commands.add_parser("examples", help="download and select puzzle example code blocks")
    examples.add_argument("day", type=day_number)
    examples.add_argument("--select", type=int, metavar="N", help="use code block N as this day's example")
    examples.add_argument("--refresh", action="store_true", help="fetch again, including newly unlocked Part 2")
    test = commands.add_parser("test", help="check expected answers for one day or all days")
    test.add_argument("solution", type=solution_id, nargs="?", help="one solution, e.g. 1b; omitted checks all solutions")
    test.add_argument("--release", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            create_day(args.solution)
        elif args.command == "add_example":
            add_example(args.day)
        elif args.command == "build":
            print(build(args.solution, args.release, args.debug))
        elif args.command == "run":
            return run_day(args)
        elif args.command == "test":
            return test_examples(args.solution, args.release)
        elif args.command == "download":
            download(args.day)
        elif args.command == "examples":
            download_examples(args.day, select=args.select, refresh=args.refresh)
        elif args.command == "open":
            url = f"https://adventofcode.com/{YEAR}/day/{args.day}"
            print(url)
            webbrowser.open(url)
    except (AocError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
