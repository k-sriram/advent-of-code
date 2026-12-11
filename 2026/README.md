# Advent of Code 2026 — fixed-form Fortran

Each solution is a standalone fixed-form `.f` program. You write all input
reading, parsing, algorithms, and output yourself. A new day contains a
`PROGRAM`/`END` skeleton and a `DEBUG` constant. The Python command runner
compiles, redirects standard input, checks standard output, and downloads puzzle
data.

## Daily workflow

From PowerShell:

```powershell
cd D:\Projects\advent-of-code\2026
python aoc.py download 1
python aoc.py run 1
```

Write your solution in `days/day01.f`. `run 1` compiles it and connects
`inputs/day01.txt` directly to the executable's standard input. No filename or
part arguments are passed to your program. Its stdout passes straight through;
timing and compiler diagnostics go to stderr.

Other commands:

```powershell
python aoc.py new 2
python aoc.py run 1 --example
python aoc.py run 1 --example 2
python aoc.py run 1 --example --debug
python aoc.py run 1 --input path/to/custom-input.txt
python aoc.py run 1 --stdin
python aoc.py run 1 --release
python aoc.py build 1
python aoc.py setup stdlib
python aoc.py open 1
```

`--stdin` reads from the terminal or from a pipe into the runner. Without it,
the runner uses the chosen input file as stdin. `--input` paths are relative to
the current working directory. All other paths are located relative to `aoc.py`.

The executable also works by itself. After `python aoc.py build 1`, this performs
direct stdin redirection in Windows (PowerShell does not implement `<`):

```powershell
cmd /c "build\debug\day01\day01.exe < inputs\day01.txt"
```

From the repository root, `python .\2026\aoc.py ...` or `./aoc.ps1 ...` runs the
same commands. `new` creates only the program source and preserves existing
solutions and examples. Use `add_example` to create the numbered input/answer
pair; no empty example placeholder is reserved.

## Multiple solutions for one day

Add a single-letter suffix to keep another implementation of the same puzzle:

```powershell
python aoc.py new 1b
python aoc.py run 1b --example
python aoc.py run 1b
python aoc.py run 1b --example --debug
python aoc.py build 1b --release
python aoc.py test 1b
```

`1b` selects `days/day01b.f`, while `1` continues to select `days/day01.f`.
`01b` and `1B` also select `day01b.f`. New variants contain the normal standalone
program skeleton and the `DEBUG` declarations on lines 2 and 3.

Variants share their day's personal input, examples, and expected output:
`1b` uses `inputs/day01.txt` or numbered examples such as `examples/day01-01.txt`.
`test 1b` checks every numbered example for Day 1. Each implementation has its
own build directory and executable, such as `build/debug/day01b/day01b.exe`.
All input options, `--debug`, and `--release` work for variants. Use the numeric
day for downloading personal
input, adding examples, or opening the puzzle: `download 1`, `add_example 1`,
and `open 1`.

`test 1` checks the original solution, `test 1b` checks that variant, and `test`
without an argument checks every existing solution, including variants.

## Program debug output

Use these standalone fixed-form declarations in your source:

```fortran
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)
```

The equivalent one-line declaration also works:

```fortran
      logical, parameter :: debug = .false.
```

`python aoc.py run 1 --debug` compiles with `DEBUG = .TRUE.`. Without the flag,
the compiled value is `.FALSE.`. This works with `--example`, `--input`, `--stdin`,
and `--release`; `build 1 --debug` also supports it. You control diagnostic output
using `IF (DEBUG)` in your program.

The runner finds these declarations by content, independently of line number.
You can insert comments or declarations before them, or between the two-line
form's declarations. Either form is matched without regard to case. It changes all
matching `DEBUG` parameters in the source, including ones in separate subroutines,
only in a generated `.f` copy in the build folder. Comments and quoted text are
left alone. Your editable source keeps its contents and line endings. Includes
beside the original source continue to work. A source without these declarations
still builds normally, but `--debug` reports the missing convention. New days include
the header automatically. Example checks compile with `DEBUG = .FALSE.`.

This flag controls your program's logical constant. Compiler debug checks remain
enabled by default, and `--release` still selects optimization.

## Language and compiler

The target is FORTRAN 77 style with the common legacy extensions encountered in
scientific codes such as TLUSTY. The [TLUSTY guide, section 2.1](https://arxiv.org/pdf/1706.01859)
describes TLUSTY as FORTRAN 77. The locally inspected distribution uses fixed
form, `COMMON`, `INCLUDE`, `PARAMETER`, and extensions such as `REAL*8` and
`LOGICAL*1`.

Source layout:

- Columns 1–5 hold an optional numeric statement label.
- A nonblank character other than `0` in column 6 continues the previous statement.
- Statements occupy columns 7–72. Type six spaces before a new statement.
- `C` in column 1 starts a comment. Use spaces rather than tabs.

The runner invokes GNU Fortran with `-std=legacy -ffixed-form
-ffixed-line-length-72`. Accidental code beyond column 72 is reported as an
error. `-fimplicit-none` requires explicit declarations to catch misspelled
variables without adding a declaration policy to the source skeleton.

`-std=legacy` accepts legacy extensions; it does not enforce a strict
FORTRAN-77-only subset. Fixed form controls layout, rather than the language
version. Your solutions can use modern language features while keeping this
layout. The scaffold supplies no input-parsing or algorithm helpers.

Debug builds use `-g -O0`, runtime/bounds checks, backtraces, floating-point
exception traps, and signed integer overflow traps. `--release` uses `-O3`.
Executables stay in `build/debug/dayNN/` or `build/release/dayNN/`.
Set `FC` to a GNU Fortran executable/path if it is not named `gfortran` on PATH.

## Optional Fortran standard library

Run this once to download, build, and check Fortran-lang's stdlib:

```powershell
python aoc.py setup stdlib
```

The first build can take several minutes. The command prints the location of
`setup.log` for the full compiler output. It finishes by compiling and running
a sorting and hash-map check. Repeating the command reuses a completed setup.

After setup, normal `build`, `run`, and `test` commands automatically supply the
module search path and link stdlib. Add the modules you want in your own source,
before `IMPLICIT NONE`, for example:

```fortran
      USE STDLIB_SORTING, ONLY: ORD_SORT
```

No special run option is needed. Solutions without stdlib also work before
setup. If a source uses a stdlib module before it is available, the runner gives
the setup command instead of attempting a download during the build.

Dependencies stay in the gitignored `.deps/` directory beside `aoc.py`. Windows
x86-64 setup downloads a private fpm executable; it does not install tools
globally or require additional Python packages. On other platforms, install
fpm 0.14 or newer first. The setup pins stdlib 0.8.1 at revision
`5e7349782ffc5ac6955360d246dc2be0490a1d76` and the Windows fpm tool at 0.14.0;
downloads are checked against their pinned SHA-256 hashes.

The library cache is specific to the compiler path, version, target, and stdlib
build flags. If you change `FC` or upgrade the compiler, rerun `setup stdlib` to
build compatible module files. The library is built with optimization; checked
and `--release` solution builds share it while retaining their own compiler
flags. Network access is only required for an uncached setup.

## Download puzzle input

```powershell
python aoc.py download 1
```

This downloads your personal input to `inputs/day01.txt`. Put only the value of
your browser's Advent of Code `session` cookie in `session.cookie`, or set
`AOC_SESSION`. The cookie and personal inputs are gitignored. A nonempty existing
input is reused. You can also save an input file yourself. Submit answers on the
Advent of Code website.

## Add an example

```powershell
python aoc.py add_example 2
```

Paste the complete example input, including empty lines. On Windows, finish by
pressing **Ctrl+Z, then Enter on a new line**. On Linux/macOS, use **Ctrl+D on an
empty line**. This ends the input read; the console remains available for the
next prompts. Enter the Part 1 and Part 2 answers, pressing Enter to leave either
answer blank when there is no expectation for that part.

The helper creates `examples/day02-mm.txt` and `examples/day02-mm.expected` at
the lowest available positive number, starting with `01` and filling gaps.
An existing input or expected file reserves its number. All example inputs use
`dayNN-MM.txt`, with matching `dayNN-MM.expected` answer files. Numbers have at
least two digits: `01`, `02`, and so on.
Existing files are never overwritten. Example text keeps its blank lines and
spaces; the expected file always has two lines so blank answers retain their
part positions. Cancelling a prompt saves nothing.

Run this command in an interactive terminal. EOF cannot separate the example
from later answers in a closed input pipe. Example inputs and expected answers
can be committed; your session cookie and personal puzzle inputs are gitignored.

Run a particular numbered example with:

```powershell
python aoc.py run 2 --example
python aoc.py run 2 --example 3
```

`--example` defaults to `01`; `--example 3` uses `examples/day02-03.txt`.
Variants share these files, so `run 2b --example 3` uses the same input.
Examples are entered with `add_example`; the runner does not download them.

## Check each part against examples

Create `examples/day01-01.expected` with the expected Part 1 answer on line 1 and
the expected Part 2 answer on line 2, then run:

```powershell
python aoc.py test 1
python aoc.py test
```

Your program's first stdout line is Part 1 and its second line is Part 2. A
program printing only one line has only supplied Part 1. Each part is checked
independently, with separate passed, failed, and skipped totals.

A missing or blank expected line means there is no expectation for that part;
its program output is printed, and the part counts as skipped. A one-line
`.expected` file checks Part 1 only.
To check Part 2 only, leave the first line blank and put its answer on line 2.
Keep the blank first line in program output as well if only printing Part 2.
`?` is an ordinary expected string, not a skip marker.

If an expected answer exists but the program supplies no line for it, that part
fails with a missing-output message. A mismatch fails only the affected part.
A runtime error makes the command fail and fails every part with an expectation
for that example. An entirely blank expected file still runs the program and
prints its answers, with both parts skipped. The command fails if any checked
part fails, any program exits with an error, or no answers were checked.

Expected files may contain at most two lines. Nonblank answers are compared
exactly, including spaces; line endings are normalized and a final newline is
optional. Additional cases use pairs such as `day01-02.txt` and
`day01-02.expected`. Cases are checked in numeric order. An input without an
expected file still runs and prints its answers as skipped. Every variant uses
the same day's examples and expectations.

The runner's own checks are `python -B -m unittest discover -s tests -v`. These
use temporary test programs, not helpers linked into your solutions.

## VS Code

Open this `2026` folder (`code .`). `Ctrl+Shift+B` prompts for the day and runs
its example. Other tasks create a day, run personal input, and check examples.
The GNU Fortran compiler must be available on VS Code's terminal PATH.
