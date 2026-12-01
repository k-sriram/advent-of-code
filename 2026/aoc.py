#!/usr/bin/env python3
"""Small, dependency-free command runner for Fortran Advent of Code solutions."""

import argparse
from html.parser import HTMLParser
import os
from pathlib import Path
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


def create_day(day):
    source = ROOT / "days" / f"day{day:02}.f90"
    example = ROOT / "examples" / f"day{day:02}.txt"
    source.parent.mkdir(parents=True, exist_ok=True)
    example.parent.mkdir(parents=True, exist_ok=True)
    template = (ROOT / "templates" / "day.f90").read_text(encoding="utf-8")
    for path, content in [(source, template.replace("@DAY@", f"{day:02}")), (example, "")]:
        if path.exists():
            print(f"Kept {path.relative_to(ROOT)}")
        else:
            path.write_text(content, encoding="utf-8")
            print(f"Created {path.relative_to(ROOT)}")
    print(f"Run: python aoc.py run {day} --example")


def compiler_command():
    # FC is a compiler executable or path, not a shell command.
    compiler = os.environ.get("FC", "gfortran")
    found = shutil.which(compiler)
    if found is None:
        raise AocError(f"Cannot find {compiler!r}. Put gfortran on PATH or set FC to its path.")
    return found


def build(day, release=False):
    source = ROOT / "days" / f"day{day:02}.f90"
    if not source.is_file():
        raise AocError(f"No day {day} yet. Run: python aoc.py new {day}")
    return compile_program(source, f"day{day:02}", release)


def compile_program(source, name, release=False):
    folder = ROOT / "build" / ("release" if release else "debug") / name
    folder.mkdir(parents=True, exist_ok=True)
    executable = folder / (name + (".exe" if os.name == "nt" else ""))
    flags = ["-std=f2018", "-Wall", "-Wextra", "-Wimplicit-interface", "-ffree-line-length-none"]
    flags += ["-O3"] if release else [
        "-g", "-O0", "-fcheck=all", "-fbacktrace", "-ffpe-trap=invalid,zero,overflow", "-ftrapv"
    ]
    command = [compiler_command(), *flags, "-J", str(folder), "-I", str(folder),
               str(ROOT / "src" / "aoc.f90"), str(source), "-o", str(executable)]
    # Always rebuild: these are tiny programs, and this avoids stale modules or flags.
    result = subprocess.run(command, cwd=folder)
    if result.returncode:
        raise AocError(f"Compilation failed (exit {result.returncode}).")
    return executable


def run_day(args):
    if args.input:
        input_file = Path(args.input).resolve()
    else:
        folder = "examples" if args.example else "inputs"
        input_file = ROOT / folder / f"day{args.day:02}.txt"
    if args.example and (not input_file.is_file() or input_file.stat().st_size == 0):
        download_examples(args.day)
        if not input_file.is_file() or input_file.stat().st_size == 0:
            raise AocError(f"Choose an example block: python aoc.py examples {args.day} --select N")
    if not input_file.is_file():
        raise AocError(f"Input not found: {input_file}\n"
                       f"Paste your input there or run: python aoc.py download {args.day}")
    if input_file.stat().st_size == 0:
        raise AocError(f"Input is empty: {input_file}. Paste the puzzle example or input first.")
    executable = build(args.day, args.release)
    start = time.perf_counter()
    result = subprocess.run([str(executable), str(input_file), args.part], cwd=ROOT)
    print(f"Time: {time.perf_counter() - start:.3f} s (execution only)", file=sys.stderr)
    return result.returncode


def read_expected(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not 1 <= len(lines) <= 2:
        raise AocError(f"{path.name}: use one line per part (at most two); ? skips a part.")
    expected = {str(i): value.strip() for i, value in enumerate(lines, 1)
                if value.strip() not in ("", "?")}
    if not expected or any(value == "TODO" for value in expected.values()):
        raise AocError(f"{path.name}: supply at least one actual expected answer.")
    return expected


def test_examples(day=None, release=False):
    days = [day] if day else sorted(int(p.stem[3:]) for p in (ROOT / "days").glob("day[0-9][0-9].f90"))
    passed = failed = cases = 0
    for number in days:
        prefix = f"day{number:02}"
        expected_files = sorted(p for p in (ROOT / "examples").glob(f"{prefix}*.expected")
                                if p.stem == prefix or p.stem.startswith(prefix + "-"))
        if not expected_files:
            print(f"SKIP {prefix}: no examples/{prefix}.expected yet")
            continue
        executable = build(number, release)
        for expected_file in expected_files:
            cases += 1
            expected = read_expected(expected_file)
            input_file = expected_file.with_suffix(".txt")
            if not input_file.is_file():
                raise AocError(f"Missing example input: {input_file}")
            part = next(iter(expected)) if len(expected) == 1 else "both"
            result = subprocess.run([str(executable), str(input_file), part], cwd=ROOT,
                                    capture_output=True, text=True)
            actual = {}
            for line in result.stdout.splitlines():
                for key in ("1", "2"):
                    label = f"Part {key}: "
                    if line.startswith(label):
                        actual[key] = line[len(label):].strip()
            if result.returncode:
                failed += len(expected)
                print(f"FAIL {expected_file.stem}: exit {result.returncode}")
                print(result.stdout + result.stderr, end="")
                continue
            for key, value in expected.items():
                if actual.get(key) == value:
                    passed += 1
                    print(f"PASS {expected_file.stem}, part {key}: {value}")
                else:
                    failed += 1
                    print(f"FAIL {expected_file.stem}, part {key}: expected {value!r}, got {actual.get(key)!r}")
    if cases == 0:
        print("No example checks ran. Add a .expected file alongside an example .txt file.")
        return 1
    print(f"{passed} passed, {failed} failed ({cases} example files)")
    return int(failed > 0)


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
                            ("download", "download and cache your personal input"),
                            ("open", "open the puzzle in your browser")]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("day", type=day_number)
        if name in ("build", "run"):
            command.add_argument("--release", action="store_true", help="use -O3 instead of debug checks")
        if name == "run":
            inputs = command.add_mutually_exclusive_group()
            inputs.add_argument("-e", "--example", action="store_true")
            inputs.add_argument("-i", "--input", help="custom input path, relative to the current directory")
            command.add_argument("-p", "--part", choices=["1", "2", "both"], default="both")
    examples = commands.add_parser("examples", help="download and select puzzle example code blocks")
    examples.add_argument("day", type=day_number)
    examples.add_argument("--select", type=int, metavar="N", help="use code block N as this day's example")
    examples.add_argument("--refresh", action="store_true", help="fetch again, including newly unlocked Part 2")
    test = commands.add_parser("test", help="check expected answers for one day or all days")
    test.add_argument("day", type=day_number, nargs="?")
    test.add_argument("--release", action="store_true")
    commands.add_parser("check", help="compile and run the shared Fortran helper checks")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            create_day(args.day)
        elif args.command == "build":
            print(build(args.day, args.release))
        elif args.command == "run":
            return run_day(args)
        elif args.command == "test":
            return test_examples(args.day, args.release)
        elif args.command == "download":
            download(args.day)
        elif args.command == "examples":
            download_examples(args.day, select=args.select, refresh=args.refresh)
        elif args.command == "open":
            url = f"https://adventofcode.com/{YEAR}/day/{args.day}"
            print(url)
            webbrowser.open(url)
        elif args.command == "check":
            executable = compile_program(ROOT / "tests" / "test_aoc.f90", "test_aoc")
            return subprocess.run([str(executable)], cwd=ROOT).returncode
    except (AocError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
