# Advent of Code 2026 — Fortran

Puzzle solutions use modern free-form Fortran. The command runner uses Python's
standard library and the GNU Fortran compiler; no Python packages, fpm, or CMake
are needed. The existing 2022–2024 solutions are independent of this setup.

## Start here (PowerShell, repository root)

```powershell
cd D:\Projects\advent-of-code
python .\2026\aoc.py --help
python .\2026\aoc.py new 1
```

Day 1 is already scaffolded. Download its example blocks, then write your solution
in `2026/days/day01.f90`. You can also paste an example into `2026/examples/day01.txt`:

```powershell
python .\2026\aoc.py examples 1
python .\2026\aoc.py examples 1 --select 1
python .\2026\aoc.py run 1 --example
python .\2026\aoc.py run 1 --example --part 1
python .\2026\aoc.py run 1
python .\2026\aoc.py run 1 --release
python .\2026\aoc.py new 2
python .\2026\aoc.py open 1
```

The shorter `./aoc.ps1 run 1 --example` works where PowerShell permits local
scripts. From inside `2026`, use `python aoc.py ...`. The runner finds its own
folders regardless of the terminal's working directory. `--input path/to/file`
selects a custom input path, relative to your current directory.

Each run compiles before executing. Debug builds enable bounds/runtime checks,
backtraces, floating-point exception traps, and signed integer overflow traps.
`--release` uses `-O3` instead. Builds stay under `2026/build/`; the reported time
covers execution, including process startup, without compilation. Set `FC` to
another GNU Fortran executable/path if needed. Sources target Fortran 2018.

## Personal input

Either paste your input into `2026/inputs/day01.txt`, or download it:

```powershell
python .\2026\aoc.py download 1
```

For downloading, put only the value of your Advent of Code `session` browser
cookie in `2026/session.cookie`, or set the `AOC_SESSION` environment variable.
The cookie file and personal inputs are gitignored. Downloads are cached and
never replace an existing nonempty input. This command only fetches input; use
the Advent of Code website to submit answers. No login is needed for local runs.

## Download examples

`python .\2026\aoc.py examples 1` downloads code blocks from the puzzle description
to `2026/examples/downloaded/day01/`, listing their numbers and puzzle parts.
HTML entities and emphasis are decoded while whitespace is preserved. If there
is only one block and your example file is empty or missing, it is selected
automatically. Multiple blocks can include worked diagrams rather than input;
inspect the numbered files and choose the one you want:

```powershell
python .\2026\aoc.py examples 1 --select 1
python .\2026\aoc.py run 1 --example
```

`--select N` explicitly sets `2026/examples/day01.txt` to block N. Without it,
an existing nonempty example is kept. `run --example` also attempts the download
when its example file is missing or empty, selecting only an unambiguous single
block. Expected answers remain yours to enter in the `.expected` file.

Public examples work without a cookie. To fetch Part 2 once you have unlocked it,
put your session cookie value in `2026/session.cookie` and refresh the cached page:

```powershell
python .\2026\aoc.py examples 1 --refresh
```

The same cookie file is used for personal input downloads. It is read only by the
downloader, never printed. Downloaded pages, example inputs, and candidate blocks
are gitignored; `.expected` files can still be committed. Pages are cached in
`2026/.cache/`; ordinary example selection and local runs reuse the cached data.

## Check examples

After implementing a part, create `2026/examples/day01.expected` with the expected
part 1 answer on line 1 and part 2 answer on line 2. These must be the answers for
your chosen example. A single line checks part 1 only; `?` skips an unknown part.
For example, a file containing `?` on line 1 and `123` on line 2 checks part 2 only.

```powershell
python .\2026\aoc.py test 1
python .\2026\aoc.py test
```

Additional cases use pairs such as `day01-small.txt` and `day01-small.expected`.
Separate files can test the two parts with different inputs. The runner invokes
only the requested part when just one answer is specified. It exits with a
failure status on a mismatch, a runtime error, or when no checks ran. Stubs return
`TODO`; there are no puzzle solutions or claimed passing puzzle examples here.

## Fortran helpers

`src/aoc.f90` exports a small `aoc` module:

```fortran
use aoc
type(text_line), allocatable :: lines(:), fields(:)
integer(int64), allocatable :: values(:)
integer(int64) :: total

lines = read_lines(input_path())
values = integers(lines(1)%text)   ! Signed integer fields as int64.
fields = split('left -> right', ' -> ')
total = sum(values)
print '(a)', str(total)
```

- `lines(i)%text` holds an exact-length line. Blank lines and trailing spaces
  are retained. There is no fixed line-length limit.
- `integers(text)` extracts signed decimal fields. A minus immediately before a
  digit is a sign: `1-3` yields `[1, -3]`. Use `split(text, '-')` for positive ranges.
- `split(text, delimiter)` uses a literal separator and retains empty fields.
- `str(integer)` converts default or 64-bit integers to strings, so part functions
  can return either numeric answers (`str(total)`) or text answers.
- Use `integer(int64)` for puzzle arithmetic and `_int64` on large constants,
  such as `10000000000_int64`. Fortran arrays and strings start at index 1.
  Fortran does not guarantee short-circuit `.and.`/`.or.` evaluation; use nested
  `if` statements when a condition protects an array or substring access.

Run `python .\2026\aoc.py check` to compile and check shared input/parsing helpers.
The runner's integration checks are `python -m unittest discover -s 2026/tests -v`.

## VS Code

Open `2026` as the VS Code folder (`code .\2026`). `Ctrl+Shift+B` runs an example
and prompts for the day. Other tasks create a day, run personal input, and check
all examples. The compiler must be available on VS Code's terminal PATH.
