# Advent of Code 2026 — FORTRAN 77 style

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
python aoc.py run 1 --example --debug
python aoc.py run 1 --input path/to/custom-input.txt
python aoc.py run 1 --stdin
python aoc.py run 1 --release
python aoc.py build 1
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
same commands. `new` preserves existing solutions and example files.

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
`1b` uses `inputs/day01.txt` or `examples/day01.txt`, and `test 1b` checks
`examples/day01*.expected`. Each implementation has its own build directory and
executable, such as `build/debug/day01b/day01b.exe`. All input options, `--debug`,
and `--release` work for variants. Use the numeric day for downloading input or
examples and opening the puzzle: `download 1`, `examples 1`, and `open 1`.

`test 1` checks the original solution, `test 1b` checks that variant, and `test`
without an argument checks every existing solution, including variants.

## Program debug output

Use these standalone fixed-form declarations in your source:

```fortran
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)
```

`python aoc.py run 1 --debug` compiles with `DEBUG = .TRUE.`. Without the flag,
the compiled value is `.FALSE.`. This works with `--example`, `--input`, `--stdin`,
and `--release`; `build 1 --debug` also supports it. You control diagnostic output
using `IF (DEBUG)` in your program.

The runner finds these declarations by content, independently of line number.
You can insert comments or declarations before or between them. It changes all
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
version. The scaffold supplies no modern Fortran modules or solution helpers.

Debug builds use `-g -O0`, runtime/bounds checks, backtraces, floating-point
exception traps, and signed integer overflow traps. `--release` uses `-O3`.
Executables stay in `build/debug/dayNN/` or `build/release/dayNN/`.
Set `FC` to a GNU Fortran executable/path if it is not named `gfortran` on PATH.

## Download puzzle input

```powershell
python aoc.py download 1
```

This downloads your personal input to `inputs/day01.txt`. Put only the value of
your browser's Advent of Code `session` cookie in `session.cookie`, or set
`AOC_SESSION`. The cookie and personal inputs are gitignored. A nonempty existing
input is reused. You can also save an input file yourself. Submit answers on the
Advent of Code website.

## Download examples

```powershell
python aoc.py examples 1
python aoc.py examples 1 --select 1
python aoc.py examples 1 --refresh
```

The first command downloads code blocks from the puzzle description into
`examples/downloaded/day01/`. A single block is selected automatically when
`examples/day01.txt` is missing or empty. Multiple blocks may include worked
diagrams: inspect them and use `--select N` to choose your example input.
Without `--select`, an existing nonempty example is kept.

`run --example` also tries downloading a missing or empty example. Public
examples need no cookie. `--refresh` fetches the page again, including Part 2 if
your session has unlocked it. Pages, selected examples, and downloaded blocks
are cached locally and gitignored. The downloader never reads or parses input
on behalf of your Fortran program.

## Check stdout against an example

Create `examples/day01.expected` containing exactly the stdout your program
should produce for `examples/day01.txt`, then run:

```powershell
python aoc.py test 1
python aoc.py test
```

There is no required answer format or part-function interface: your program
chooses what to print. The checker compares all stdout, preserving spaces and
blank lines; line endings are normalized and a single final newline is optional.
`?` has no special meaning. Additional cases use pairs such as `day01-small.txt`
and `day01-small.expected`. Expected files may be committed. A mismatch, runtime
error, or absence of checks returns a failure status.

The runner's own checks are `python -B -m unittest discover -s tests -v`. These
use temporary test programs, not helpers linked into your solutions.

## VS Code

Open this `2026` folder (`code .`). `Ctrl+Shift+B` prompts for the day and runs
its example. Other tasks create a day, run personal input, and check examples.
The GNU Fortran compiler must be available on VS Code's terminal PATH.
