"""Reusable maze generator for A-Maze-ing.

Each cell is stored as a 4-bit int, the same encoding as the output file:
a set bit means that wall is CLOSED.

    bit 0 (1) = North
    bit 1 (2) = East
    bit 2 (4) = South
    bit 3 (8) = West
"""

import random
from collections import deque

# Bit numbers for each direction.
N, E, S, W = 0, 1, 2, 3

# Step (dx, dy) for each direction. y grows DOWNWARDS: row 0 is the top line.
DELTA: dict[int, tuple[int, int]] = {
    N: (0, -1),
    E: (1, 0),
    S: (0, 1),
    W: (-1, 0),
}

STEP_TO_DIR: dict[tuple[int, int], int] = {v: k for k, v in DELTA.items()}

# The same physical wall, seen from the cell on the other side.
OPPOSITE: dict[int, int] = {N: S, E: W, S: N, W: E}

# Letters for the shortest-path string.
LETTER: dict[int, str] = {N: "N", E: "E", S: "S", W: "W"}

# The 42 pattern. The '#' indicate blocked cells
PATTERN_42: list[str] = [
    "#...###",
    "#.....#",
    "###.###",
    "..#.#..",
    "..#.###",
]

Coord = tuple[int, int]


class MazeGenerator:
    """Generate a maze on a WIDTH x HEIGHT grid.

    Attributes:
        width: Number of columns.
        height: Number of rows.
        entry: Entry cell as (x, y).
        exit: Exit cell as (x, y).
        perfect: True for a single-path maze, False for a Pac-Man board.
        seed: Seed actually used (stored so a maze can be recreated).
        grid: grid[y][x] holds the 4-bit wall value of each cell.
        blocked: Cells belonging to the "42" pattern (never carved).
        has_42: True if the maze contains the 42 pattern.
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: Coord,
        exit_: Coord,
        perfect: bool = True,
        seed: int | None = None,
    ) -> None:
        """Store the parameters. Nothing is generated until generate()."""
        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit_
        self.perfect = perfect
        self.seed = seed if seed is not None else random.randrange(2**32)
        # Private stream: nobody else in the program can shift our sequence.
        self._rng = random.Random(self.seed)
        self.grid: list[list[int]] = [[0xF] * width for _ in range(height)]
        self.blocked: set[Coord] = set()
        self.has_42: bool = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self) -> None:
        """Build a new maze in self.grid.

        Plan:
            1. Reset every cell to 0xF (all walls closed).
            2. Place the "42" pattern in self.blocked, centred so the
               centre cell lands in the gap column. If it doesn't fit
               (with a margin from the border), print a warning and skip.
            3. Carve with the recursive backtracker, treating blocked
               cells as unavailable.
            4. If not perfect: braid the dead ends.
        """
        self.grid = [[0xF] * self.width for _ in range(self.height)]
        self.blocked = set()
        self.has_42 = self._place_42()
        self._carve()
        if not self.perfect:
            self._braid()

    def solve(self) -> str:
        """Return the shortest path from entry to exit as N/E/S/W letters.

        BFS from the entry, recording came_from[neighbour] = current.
        Then walk back from the exit and reverse the letters.
        """
        came_from: dict[Coord, Coord] = {self.entry: self.entry}
        queue: deque[Coord] = deque([self.entry])
        while queue:
            current = queue.popleft()
            if current == self.exit:
                break
            x, y = current
            for d, (dx, dy) in DELTA.items():
                nx, ny = x + dx, y + dy
                if (nx, ny) in came_from:
                    continue
                if self.grid[y][x] & (1 << d):
                    continue  # wall is closed
                came_from[(nx, ny)] = current
                queue.append((nx, ny))
        if self.exit not in came_from:
            raise ValueError(f"Exit {self.exit} is not reachable"
                             f" from entry {self.entry}")
        cell = self.exit
        letters: list[str] = []
        while cell != self.entry:
            prev = came_from[cell]
            dx, dy = cell[0] - prev[0], cell[1] - prev[1]
            direction = STEP_TO_DIR[(dx, dy)]
            letters.append(LETTER[direction])
            cell = prev
        return "".join(reversed(letters))

    def to_hex_lines(self) -> list[str]:
        """Return one string per row, one uppercase hex digit per cell."""
        return ["".join(f"{cell:X}" for cell in row) for row in self.grid]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _in_bounds(self, x: int, y: int) -> bool:
        """Return True if (x, y) is inside the grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def _open_wall(self, x: int, y: int, d: int) -> None:
        """Open the wall on side d of (x, y), on BOTH sides of the wall.

        This must be the only place walls are ever opened: that is what
        guarantees the output is coherent.
        """
        if not self._in_bounds(x, y):
            raise ValueError(f"Cell ({x}, {y}) is out of bounds")
        dx, dy = DELTA[d]
        nx, ny = x + dx, y + dy
        if not self._in_bounds(nx, ny):
            raise ValueError(f"Cannot open {LETTER[d]} wall of ({x}, {y}): "
                             "border wall")
        self.grid[y][x] &= ~(1 << d)
        self.grid[ny][nx] &= ~(1 << OPPOSITE[d])

    def _place_42(self) -> bool:
        """Fill self.blocked with the pattern. Return False if too small."""
        pw, ph = len(PATTERN_42[0]), len(PATTERN_42)
        if self.width < pw + 2 or self.height < ph + 2:
            return False
        shape = {
            (x, y)
            for y, row in enumerate(PATTERN_42)
            for x, char in enumerate(row)
            if char == "#"
            }
        ox = self.width // 2 - pw // 2
        oy = self.height // 2 - ph // 2
        self.blocked = {(x + ox, y + oy) for x, y in shape}
        return True

    def _carve(self) -> None:
        """Recursive backtracker (uses a stack, not real recursion)."""
        start: Coord = (0, 0)
        visited: set[Coord] = set(self.blocked)
        visited.add(start)
        stack: list[Coord] = [start]
        while stack:
            x, y = stack[-1]
            valid: list[tuple[int, Coord]] = []
            for d, (dx, dy) in DELTA.items():
                nx, ny = x + dx, y + dy
                if self._in_bounds(nx, ny) and (nx, ny) not in visited:
                    valid.append((d, (nx, ny)))
            if valid:
                d, (nx, ny) = self._rng.choice(valid)
                self._open_wall(x, y, d)
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                stack.pop()

    def _braid(self) -> None:
        """Open an extra wall on each dead end (PERFECT=False only).

        A wall is off-limits if it is on the border, touches a blocked
        cell, or would complete a 3x3 open area.
        """
        dead_ends = [
            (x, y)
            for y, row in enumerate(self.grid)
            for x, cell in enumerate(row)
            if bin(cell).count("1") == 3  # Checks for blocked cells for free
        ]
        self._rng.shuffle(dead_ends)
        for x, y in dead_ends:
            if bin(self.grid[y][x]).count("1") != 3:
                continue
            candidates: list[int] = []
            for d, (dx, dy) in DELTA.items():
                nx, ny = x + dx, y + dy
                if (
                    self.grid[y][x] & (1 << d)
                    and self._in_bounds(nx, ny)
                    and (nx, ny) not in self.blocked
                    and not self._makes_3x3(x, y, d)
                ):
                    candidates.append(d)
            if candidates:
                self._open_wall(x, y, self._rng.choice(candidates))

    def _block_is_open(self, bx: int, by: int) -> bool:
        """Checks if a given 3x3 block of cells does not have any internal
        walls. Returns True if there are no internal walls and False otherwise
        """
        for row in range(3):
            for col in range(3):
                cell = self.grid[by + row][bx + col]
                if cell & (1 << E) and col != 2:
                    return False
                if cell & (1 << S) and row != 2:
                    return False
        return True

    def _makes_3x3(self, x: int, y: int, d: int) -> bool:
        """Return True if opening wall d of (x, y) creates a 3x3 room."""
        dx, dy = DELTA[d]
        nx, ny = x + dx, y + dy
        cell = self.grid[y][x]
        neighbour = self.grid[ny][nx]
        self._open_wall(x, y, d)
        found = False
        for bx in range(x - 2, x + 1):
            for by in range(y - 2, y + 1):
                if (
                    not self._in_bounds(bx, by)
                    or not self._in_bounds(bx + 2, by + 2)
                ):
                    continue
                if self._block_is_open(bx, by):
                    found = True
        self.grid[y][x] = cell
        self.grid[ny][nx] = neighbour
        return found
