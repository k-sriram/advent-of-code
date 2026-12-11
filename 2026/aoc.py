#!/usr/bin/env python3
"""Small, dependency-free command runner for Fortran Advent of Code solutions."""

import argparse
import hashlib
import json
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
import zipfile

ROOT = Path(__file__).resolve().parent
YEAR = 2026
STDLIB_VERSION = "0.8.1"
STDLIB_REVISION = "5e7349782ffc5ac6955360d246dc2be0490a1d76"
STDLIB_URL = f"https://codeload.github.com/fortran-lang/stdlib/zip/{STDLIB_REVISION}"
STDLIB_SHA256 = "a0af08ab12dd35d48e19f1818e629764b776c3d7fbd1e2270fc6f4538876da3b"
STDLIB_FLAGS = "-O2 -Wno-external-argument-mismatch"
FPM_VERSION = "0.14.0"
FPM_URL = (f"https://github.com/fortran-lang/fpm/releases/download/v{FPM_VERSION}/"
           f"fpm-{FPM_VERSION}-windows-x86_64-gcc-14.exe")
FPM_SHA256 = "d6028f732093e64fc8d16939ed5d9ec71adf25ea89a74dfe2540238366f3769e"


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


def example_number(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("example number must be a positive integer") from None
    if number < 1:
        raise argparse.ArgumentTypeError("example number must be a positive integer")
    return number


def example_cases(day):
    folder = ROOT / "examples"
    numbers = set()
    for path in folder.glob(f"day{day:02}-*"):
        match = re.fullmatch(rf"day{day:02}-([0-9]+)\.(?:txt|expected)", path.name)
        if path.is_file() and match:
            number = int(match[1])
            if number > 0 and match[1] == f"{number:02}":
                numbers.add(number)
    return [folder / f"day{day:02}-{number:02}" for number in sorted(numbers)]


def create_day(solution):
    source = ROOT / "days" / f"day{solution}.f"
    source.parent.mkdir(parents=True, exist_ok=True)
    template = (ROOT / "templates" / "day.f").read_text(encoding="utf-8")
    if source.exists():
        print(f"Kept {source.relative_to(ROOT)}")
    else:
        source.write_text(template.replace("@DAY@", solution.upper()), encoding="utf-8")
        print(f"Created {source.relative_to(ROOT)}")
    print(f"Add an example: python aoc.py add_example {int(solution[:2])}")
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


def compiler_identity(compiler):
    values = {"path": str(Path(compiler).resolve()), "flags": STDLIB_FLAGS}
    for key, option in [("version", "--version"), ("target", "-dumpmachine")]:
        result = subprocess.run([compiler, option], capture_output=True, text=True)
        if result.returncode or not result.stdout.strip():
            raise AocError(f"Cannot identify compiler: {compiler} {option}")
        values[key] = result.stdout.splitlines()[0].strip()
    return values


def stdlib_cache(compiler):
    identity = compiler_identity(compiler)
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:12]
    return ROOT / ".deps" / "stdlib" / f"{STDLIB_REVISION[:12]}-{key}", identity


def stdlib_ready(folder, identity):
    try:
        metadata = json.loads((folder / "ready.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    prefix = folder / "install"
    return (metadata == {"revision": STDLIB_REVISION, "compiler": identity}
            and all((prefix / name).is_file() for name in [
                "include/stdlib_sorting.mod", "include/stdlib_hashmaps.mod", "lib/libstdlib.a"]))


def stdlib_arguments(compiler, source):
    if (ROOT / ".deps" / "stdlib").is_dir():
        folder, identity = stdlib_cache(compiler)
        if stdlib_ready(folder, identity):
            prefix = folder / "install"
            return ["-I", str(prefix / "include"), "-L", str(prefix / "lib"), "-lstdlib"]
    for line in source.read_bytes().splitlines():
        if line[:1].upper() in (b"C", b"*", b"!"):
            continue
        if re.match(rb"[ \t]*use(?:[ \t]*,[ \t]*non_intrinsic[ \t]*::|[ \t]*::|[ \t]+)"
                    rb"[ \t]*stdlib_\w+\b", line[6:72], re.I):
            raise AocError("Fortran stdlib is not set up for this compiler.\n"
                           "Run: python aoc.py setup stdlib")
    return []


def download_dependency(url, target, expected_sha256):
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == expected_sha256:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".download")
    print(f"Downloading {target.name}...", file=sys.stderr, flush=True)
    try:
        # Windows curl uses the Windows certificate store, unlike some Python builds.
        curl = shutil.which("curl.exe") if os.name == "nt" else None
        if curl:
            result = subprocess.run([curl, "--fail", "--location", "--silent", "--show-error",
                                     "--output", str(temporary), url], capture_output=True, text=True)
            if result.returncode:
                raise AocError(f"Dependency download failed: {result.stderr.strip()}")
        else:
            request = urllib.request.Request(url, headers={"User-Agent": "advent-of-code-stdlib-setup"})
            with urllib.request.urlopen(request, timeout=120) as response, temporary.open("wb") as stream:
                shutil.copyfileobj(response, stream)
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != expected_sha256:
            raise AocError(f"Checksum mismatch for {target.name}; nothing was installed.")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def stdlib_source(archive, source):
    source.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            relative = Path(member.filename).relative_to(f"stdlib-{STDLIB_REVISION}")
            destination = source / relative
            if not destination.resolve().is_relative_to(source.resolve()):
                raise AocError("Invalid path in stdlib archive.")
            if member.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(member) as incoming, destination.open("wb") as outgoing:
                    shutil.copyfileobj(incoming, outgoing)
    # Install only the library; upstream's test-only dependency is unnecessary here.
    manifest = source / "fpm.toml"
    text = re.sub(r"(?ms)^\[dev-dependencies\][^\[]*", "", manifest.read_text(encoding="utf-8"))
    text += "\n[build]\nauto-tests = false\nauto-examples = false\n"
    manifest.write_text(text, encoding="utf-8")


def setup_step(command, folder, log, env=None):
    result = subprocess.run(command, cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise AocError(f"Stdlib setup failed (exit {result.returncode}). See {log.name}")


def setup_stdlib():
    compiler = compiler_command()
    folder, identity = stdlib_cache(compiler)
    prefix = folder / "install"
    if stdlib_ready(folder, identity):
        print(f"stdlib {STDLIB_VERSION} is ready: {prefix}")
        return
    if os.name == "nt":
        fpm = ROOT / ".deps" / "tools" / f"fpm-{FPM_VERSION}.exe"
        download_dependency(FPM_URL, fpm, FPM_SHA256)
    else:
        fpm = shutil.which("fpm")
        if not fpm:
            raise AocError("Install fpm 0.14 or newer, then run: python aoc.py setup stdlib")
    archive = ROOT / ".deps" / "downloads" / f"stdlib-{STDLIB_REVISION[:12]}.zip"
    download_dependency(STDLIB_URL, archive, STDLIB_SHA256)
    source = folder / "src"
    stdlib_source(archive, source)
    folder.mkdir(parents=True, exist_ok=True)
    log_path = folder / "setup.log"
    print(f"Building stdlib {STDLIB_VERSION} with {identity['version']}.\n"
          f"This can take several minutes. Build log: {log_path}", file=sys.stderr, flush=True)
    env = os.environ.copy()
    env["FPM_FC"] = compiler
    # Use the same toolchain for stdlib's C sources when available.
    c_compiler = Path(compiler).with_name("gcc.exe" if os.name == "nt" else "gcc")
    if c_compiler.is_file():
        env["FPM_CC"] = str(c_compiler)
    with log_path.open("w", encoding="utf-8") as log:
        setup_step([str(fpm), "install", "--profile", "release", "--compiler", compiler,
                    "--flag", STDLIB_FLAGS, "--jobs", "2", "--prefix", str(prefix)], source, log, env)
        probe = folder / "check.f90"
        probe.write_text("""program check_stdlib
use stdlib_sorting, only: ord_sort
use stdlib_hashmaps, only: chaining_hashmap_type
implicit none
integer :: values(3) = [3, 1, 2]
type(chaining_hashmap_type) :: names
logical :: exists
call ord_sort(values)
if (any(values /= [1, 2, 3])) stop 1
call names%init()
call names%map_entry('check', 42)
call names%key_test('check', exists)
if (.not. exists) stop 2
end program
""", encoding="utf-8")
        executable = folder / ("check.exe" if os.name == "nt" else "check")
        setup_step([compiler, "-I", str(prefix / "include"), str(probe), "-L", str(prefix / "lib"),
                    "-lstdlib", "-o", str(executable)], folder, log)
        setup_step([str(executable)], folder, log)
    metadata = {"revision": STDLIB_REVISION, "compiler": identity}
    (folder / "ready.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    if not stdlib_ready(folder, identity):
        raise AocError(f"Stdlib setup is incomplete. See {log_path}")
    print(f"stdlib {STDLIB_VERSION} is ready: {prefix}")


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
            rb"( {6}[ \t]*LOGICAL[ \t]*,[ \t]*PARAMETER[ \t]*::[ \t]*DEBUG[ \t]*=[ \t]*)"
            rb"(\.(?:TRUE|FALSE)\.)([ \t]*(?:!.*)?\r?\n?)",
            line, re.I)
        if match:
            declaration = True
        else:
            match = re.fullmatch(
                rb"( {6}PARAMETER[ \t]*\([ \t]*DEBUG[ \t]*=[ \t]*)(\.(?:TRUE|FALSE)\.)([ \t]*\)[ \t]*(?:!.*)?\r?\n?)",
                line, re.I)
        if match:
            parameters.append((index, match))
    if not declaration or not parameters:
        if debug:
            raise AocError(f"{source.name}: --debug requires standalone 'LOGICAL DEBUG' "
                           "and 'PARAMETER (DEBUG = .FALSE.)' declarations, or "
                           "'LOGICAL, PARAMETER :: DEBUG = .FALSE.', in fixed form.")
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
    compiler = compiler_command()
    libraries = stdlib_arguments(compiler, compile_source)
    command = [compiler, *flags, "-I", str(source.parent), str(compile_source),
               *libraries, "-o", str(executable)]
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
    elif args.example is not None:
        input_file = ROOT / "examples" / f"day{day:02}-{args.example:02}.txt"
        if not input_file.is_file():
            raise AocError(f"Example input not found: {input_file}\n"
                           f"Add one with: python aoc.py add_example {day}")
    else:
        input_file = ROOT / "inputs" / f"day{day:02}.txt"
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
        label = f"day{selected}"
        examples = example_cases(int(selected[:2]))
        if not examples:
            print(f"SKIP {label}: no numbered examples for day {int(selected[:2])}")
            continue
        executable = None
        for example in examples:
            cases += 1
            expected_file = example.with_suffix(".expected")
            expected = read_expected(expected_file) if expected_file.is_file() else [None, None]
            input_file = example.with_suffix(".txt")
            if not input_file.is_file():
                raise AocError(f"Missing example input: {input_file}")
            if executable is None:
                executable = build(selected, release)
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
            inputs.add_argument("-e", "--example", nargs="?", const=1, type=example_number,
                                metavar="N", help="use numbered example N (default: 1)")
            inputs.add_argument("-i", "--input", help="custom input path, relative to the current directory")
            inputs.add_argument("--stdin", action="store_true", help="read from the terminal or an incoming pipe")
    setup = commands.add_parser("setup", help="download, build, and cache optional libraries")
    setup.add_argument("library", choices=["stdlib"])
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
        elif args.command == "setup":
            setup_stdlib()
        elif args.command == "download":
            download(args.day)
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
