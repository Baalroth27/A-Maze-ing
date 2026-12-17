*This project has been created as part of the 42 curriculum by natfonse, ilbozhek.*

# A-Maze-ing

## Description

**A-Maze-ing** is a maze generator and terminal visualizer built in Python. Its goal is to generate mazes—both perfect mazes (with a single path between any two cells) and imperfect/braided mazes—using deterministic seeds, export/parse structured maze data, render them in the terminal using Unicode half-block characters (`▀`) and 24-bit ANSI RGB colors, and expose the core generation logic as a standalone, reusable Python package (`mazegen`).

## Instructions

### Quick start (Makefile)

```bash
make install     # install dependencies (flake8, mypy, pytest, build)
make run         # run with the default config.txt
make run CONFIG=other.txt   # run with another config file
make debug       # run under pdb (n = next, c = continue, q = quit)
make lint        # flake8 + mypy with the required flags
make lint-strict # flake8 + mypy --strict
make clean       # remove __pycache__, .mypy_cache, build artifacts
```

### Using the program

Once running, the maze is displayed with a menu:

1. Re-generate a new maze
2. Show / hide the shortest path
3. Rotate the wall colours
4. Quit

### Prerequisites

- Python 3.10+
- A virtual environment (`venv`) and `build` (`python -m pip install --upgrade pip build`) if building or testing package distribution artifacts

### Installation & Building the Package

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Build the distributable package (mazegen-*.whl) and place it at the repository root:
   ```bash
   python -m pip install --upgrade pip build
   python -m build
   cp dist/mazegen-1.0.0-py3-none-any.whl .
   ```

3. To install mazegen into a virtual environment for reuse:
   ```bash
   pip install ./mazegen-1.0.0-py3-none-any.whl
   ```

### Execution

Run the program with the following command:
   ```bash
   python3 a_maze_ing.py config.txt
   ```

## Configuration File Format

One `KEY=VALUE` pair per line. Spaces around `=` are allowed, blank lines and
lines starting with `#` are ignored. Each key may appear only once, and
unknown keys are rejected (so typos are caught). Keys are case-insensitive.

| Key           | Required | Type / format       | Rules                                                              |
|---------------|----------|---------------------|--------------------------------------------------------------------|
| `WIDTH`       | yes      | integer             | ≥ 1 (the "42" pattern needs at least 9)                            |
| `HEIGHT`      | yes      | integer             | ≥ 1 (the "42" pattern needs at least 7)                            |
| `ENTRY`       | yes      | `x,y`               | inside the maze, not inside the "42", different from `EXIT`        |
| `EXIT`        | yes      | `x,y`               | inside the maze, not inside the "42", different from `ENTRY`       |
| `OUTPUT_FILE` | yes      | file path           | not empty; the folder must exist                                   |
| `PERFECT`     | yes      | `True` / `False`    | case-insensitive; `True` = single path, `False` = Pac-Man board    |
| `SEED`        | no       | integer             | same seed gives the same maze; omitted means a random seed         |

Coordinates are zero-based: `0,0` is the top-left cell and
`WIDTH-1,HEIGHT-1` is the bottom-right one.

If the maze is too small for the "42" pattern, a warning is shown and the
maze is generated without it. Any other invalid value stops the program
with an error message naming the key.

Example (`config.txt`):

```
# A-Maze-ing default configuration
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=False
SEED=42
```

## Maze Generation Algorithm

The maze is generated with a **recursive backtracker** (randomised depth-first
search), implemented iteratively with an explicit stack rather than real
recursion. Starting from one cell, it repeatedly moves to a random unvisited
neighbour, opening the wall between them, and backtracks when it reaches a
dead end. Because it only ever carves into unvisited cells, the result is a
spanning tree: every cell is reachable and there is exactly one path between
any two cells, i.e. a perfect maze. The shortest path is then found with a
breadth-first search (BFS).

The "42" pattern is handled by marking its cells as visited before carving
starts, so the backtracker never enters them and they stay fully closed.

For the default Pac-Man mode (`PERFECT=False`), the perfect maze is then
**braided**: every dead end gets one extra wall opened, chosen at random among
walls that are not on the border, do not lead into the "42", and would not
create a 3x3 open area. Each opened wall adds one loop, so the board gets many
independent routes and, in practice, no dead ends at all.

All randomness comes from a private `random.Random(seed)`, so the same seed
always produces the same maze.

### Why this algorithm

- **Correct by construction:** connectivity and the single path in perfect
  mode come from the algorithm itself, with no extra checks needed.
- **One base for both modes:** Pac-Man mode is the perfect maze plus braiding,
  so both modes share the same generator.
- **The "42" is trivial to support:** blocked cells are just pre-visited.
- **No recursion limit:** using an explicit stack instead of recursion avoids
  Python's default recursion limit (about 1000 calls), which a real
  recursive version would hit on large mazes.

## Terminal Visualization (Unicode Half-Blocks & ANSI RGB)

The CLI renderer does not perform maze generation or pathfinding; instead, it renders an already generated or parsed maze structure in the terminal:

- **Unicode half-block (`▀`) vertical packing:** Each character cell represents two stacked vertical pixels, allowing denser, cleaner maze walls, corridors, entry/exit markers, and solution paths within standard terminal dimensions.
- **24-bit ANSI TrueColor (`fg_rgb` / `bg_rgb`):** Uses foreground RGB escapes (`\033[38;2;r;g;bm`) for the upper half of `▀` and background RGB escapes (`\033[48;2;r;g;bm`) for the lower half (as well as foreground text/status coloring in the CLI), followed by a reset sequence (`\033[0m`) so color styling never leaks to subsequent lines.
- **Interactive CLI loop (`run_cli`):** Displays the rendered maze and handles user actions/redraws cleanly while keeping display logic separated from `MazeGenerator`.

## Reusable Package (mazegen)

The mazegen package isolates maze generation from CLI and rendering concerns so it can be imported and reused independently in other projects (licensed under the MIT License in LICENSE.md).

- Public API: mazegen/__init__.py exports MazeGenerator.

- Decoupled design: MazeGenerator does not depend on CLI menus, terminal color helpers, or configuration file parsing.

### Using the generator

```python
from mazegen import MazeGenerator

# Create a generator: size, entry/exit as (x, y), mode and seed
maze = MazeGenerator(
    width=20,
    height=15,
    entry=(0, 0),
    exit_=(19, 14),
    perfect=True,   # False = braided Pac-Man board
    seed=42,        # same seed -> same maze; omit for a random one
)
maze.generate()     # call again to get a new maze from the same stream

# The structure: grid[y][x] is a 4-bit int, a set bit = closed wall
# bit 0 = North, bit 1 = East, bit 2 = South, bit 3 = West
cell = maze.grid[0][0]
east_open = not (cell & (1 << 1))

maze.blocked        # set of (x, y) cells forming the "42" pattern
maze.has_42         # False if the maze was too small for the pattern
maze.to_hex_lines() # rows as hex strings, one digit per cell

# A solution: the shortest path from entry to exit
path = maze.solve() # e.g. "EESSE..."
```

## Team and Project Management

### Roles

- **ilbozhek:** maze generation (`mazegen` package: `MazeGenerator`,
  recursive backtracker, braiding, "42" pattern, BFS solver), config parsing
  and validation (`config.py`), main program (`a_maze_ing.py`), Makefile.
- **natfonse:** terminal visualizer and interactive menu, `LICENSE.md`,
  packaging (`pyproject.toml`).
- **Both:** README.

### Planning and how it evolved

Our initial plan only covered the main split: one of us on generation, the
other on visualization. Early on we agreed on the output file format as the
contract between the two halves, so both could be developed in parallel and
tested independently. Once the generator and the visualizer were working
and integrated, we divided the remaining tasks (config parsing, Makefile,
packaging, license, README) as they came up.

### What worked well

- **Agreeing on the maze format early.** It made combining our code
  straightforward: the visualizer's `run_cli` took exactly the arguments
  that `MazeGenerator`'s attributes and methods already provide, so the
  integration was mostly passing values through.
- **Testing as we went.** Unit tests (pytest) and the provided
  `maze_analyzer.py` caught inconsistencies early, before they could spread
  into other parts of the code.

### What could be improved

- **Collaboration and syncing.** We didn't use a shared GitHub repository for
  day-to-day work, and moving code between machines caused problems: commits
  left unpushed on one machine, and work kept on a USB drive that was once
  left on campus. Next time we would use a shared repository from day one,
  with frequent commits and pushes.
- **Planning.** Only the generator/visualizer split was planned up front; the
  remaining tasks were divided as they came up. Planning the full task list
  at the start would have made the workload clearer.

### Tools Used

- **Version control:** Git, GitHub and 42 Vogsphere.
- **Environment and packaging:** `venv`, `pip`, `setuptools` and `build`
  (wheel packaging via `pyproject.toml`).
- **Code quality:** `flake8` (style) and `mypy` (static type checking),
  both run through `make lint`.
- **Testing:** `pytest` for unit tests (wall coherence, tree property of
  perfect mazes, BFS path validity, 3x3 detection), the provided
  `maze_analyzer.py` to check output files, and a script that runs the
  program against broken config files.
- **Editor:** VS Code.

### Advanced Features

Half-block Unicode + 24-bit ANSI RGB rendering: Uses ▀ paired with fg_rgb (top half) and bg_rgb (bottom half) and \033[0m reset sequences to pack vertical resolution cleanly in the terminal.

Seeded & Perfect/Imperfect generation: Supports reproducible seeds via SEED / seed and toggleable PERFECT mode.

## Resources

### Maze algorithms
- [Maze generation algorithm](https://en.wikipedia.org/wiki/Maze_generation_algorithm), Wikipedia
- [Breadth-first search](https://en.wikipedia.org/wiki/Breadth-first_search), Wikipedia

### Python
- [`random`: seeding and reproducibility](https://docs.python.org/3/library/random.html)
- [`collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque)
- [`dataclasses`](https://docs.python.org/3/library/dataclasses.html)
- [pytest documentation](https://docs.pytest.org/)

### Packaging and licensing
- [Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/), Python Packaging User Guide
- [PEP 427: The Wheel Binary Package Format](https://peps.python.org/pep-0427/)
- [MIT License](https://choosealicense.com/licenses/mit/), choosealicense.com

### Terminal rendering
- [ANSI escape codes](https://en.wikipedia.org/wiki/ANSI_escape_code), Wikipedia (24-bit colour: `38;2;r;g;b` / `48;2;r;g;b`)

### Use of AI

- **As a tutor (main use):** AI was used to learn and understand new concepts
  as they came up, e.g. recursive backtracking with an explicit stack, BFS
  for the shortest path, bitmasks for wall encoding, seeding random
  generation, dataclasses, pytest, Python packaging concepts and
  understanding the difference between fg_rgb and bg_rgb in terminal rendering. The approach was question-driven: reasoning through each problem rather than receiving solutions.
- **Core code written by us:** the generation algorithm, braiding, the 3x3
  check, the BFS solver, config parsing/validation, the visualization and the main program
  were written by the team; AI reviewed this code and pointed out bugs,
  which we then fixed ourselves.
- **Generated with AI and reviewed by us:** the initial skeleton of
  `MazeGenerator` (method stubs and docstrings, no logic),some unit tests
  and a broken-config test script, some docstrings, and help drafting and structuring
  this README.

