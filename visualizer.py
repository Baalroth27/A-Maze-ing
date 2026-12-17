import sys
from typing import Callable, Optional

RESET: str = "\033[0m"

WALL_PALETTES: list[tuple[int, int, int]] = [
    (212, 214, 218),  # Light gray
    (110, 195, 255),  # Light blue
    (130, 230, 160),  # Light green
    (245, 200, 95),   # Yellow/gold
    (215, 140, 255),  # Lilac
]


def fg_rgb(r: int, g: int, b: int) -> str:
    """Build an ANSI escape sequence for 24-bit foreground color.

    Args:
        r: Red channel value (0-255).
        g: Green channel value (0-255).
        b: Blue channel value (0-255).

    Returns:
        ANSI foreground escape sequence string.
    """
    return f"\033[38;2;{r};{g};{b}m"


def bg_rgb(r: int, g: int, b: int) -> str:
    """Build an ANSI escape sequence for 24-bit background color.

    Args:
        r: Red channel value (0-255).
        g: Green channel value (0-255).
        b: Blue channel value (0-255).

    Returns:
        ANSI background escape sequence string.
    """
    return f"\033[48;2;{r};{g};{b}m"


def clear_screen() -> None:
    """Clear the terminal screen and move the cursor to the top-left corner."""
    sys.stdout.write("\033[H\033[J")
    sys.stdout.flush()


def to_hex_lines(raw_hex: str, width: int) -> list[str]:
    """Split a raw hexadecimal string into rows of fixed width.

    Args:
        raw_hex: Raw hexadecimal grid string, possibly containing whitespace.
        width: Number of hexadecimal characters per row.

    Returns:
        List of hexadecimal row strings.
    """
    cleaned: str = "".join(raw_hex.split())
    if not cleaned:
        return []
    if width <= 0:
        return [cleaned]
    return [cleaned[i: i + width] for i in range(0, len(cleaned), width)]


def parse_coord(line: str) -> tuple[int, int]:
    """Parse a comma-separated coordinate pair into integer ``(x, y)``.

    Args:
        line: Line formatted as ``"x,y"``.

    Returns:
        Tuple containing ``(x, y)`` integer coordinates.

    Raises:
        ValueError: If the line does not contain exactly two comma-separated
        values.
    """
    parts: list[str] = [p.strip() for p in line.split(",")]
    if len(parts) != 2:
        raise ValueError(f"Invalid coordinate line: {line!r}")
    return int(parts[0]), int(parts[1])


def load_maze_file(
    filepath: str,
) -> tuple[list[str], tuple[int, int], tuple[int, int], str]:
    """Load maze grid, entry/exit coordinates, and path string from a text
    file.

    Args:
        filepath: Path to the maze ``.txt`` file.

    Returns:
        A tuple ``(grid_str, entry, exit_, path_str)`` with the parsed maze
        data.

    Raises:
        ValueError: If the file does not contain enough non-empty lines.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        non_empty_lines: list[str] = [
            line.strip() for line in f if line.strip()
            ]

    if len(non_empty_lines) < 4:
        raise ValueError("Incomplete maze file.")

    path_str: str = non_empty_lines[-1]
    exit_: tuple[int, int] = parse_coord(non_empty_lines[-2])
    entry: tuple[int, int] = parse_coord(non_empty_lines[-3])
    grid_parts: list[str] = non_empty_lines[:-3]

    grid_str: list[str]
    width: int
    if len(grid_parts) == 1:
        width = exit_[0] + 1
        grid_str = to_hex_lines(grid_parts[0], width)
    else:
        width = len(grid_parts[0])
        grid_str = [to_hex_lines(part, width)[0] for part in grid_parts]

    return grid_str, entry, exit_, path_str


def render_maze(
    grid_str: list[str],
    entry: tuple[int, int],
    exit_: tuple[int, int],
    path_str: str = "",
    show_path: bool = False,
    wall_rgb: tuple[int, int, int] = WALL_PALETTES[0],
) -> str:
    """Render the maze and optional solution path into an ANSI block string.

    Args:
        grid_str: Rows of hexadecimal wall bitmasks representing the maze.
        entry: Entry cell coordinates as ``(x, y)``.
        exit_: Exit cell coordinates as ``(x, y)``.
        path_str: Direction sequence (``N``, ``S``, ``E``, ``W``) from entry
        to exit.
        show_path: Whether to highlight ``path_str`` on the rendered canvas.
        wall_rgb: RGB color tuple used for maze walls.

    Returns:
        Multi-line ANSI-colored string using upper half-block characters ``▀``.
    """
    rows: int = len(grid_str)
    cols: int = len(grid_str[0])

    # Expanded canvas codes (2*rows + 1) x (2*cols + 1):
    # 0 = empty space, 1 = wall, 2 = '42' block, 3 = path, 4 = entry, 5 = exit
    h: int = rows * 2 + 1
    w: int = cols * 2 + 1
    canvas: list[list[int]] = [[0] * w for _ in range(h)]

    # Outer border
    for r in range(h):
        canvas[r][0] = 1
        canvas[r][w - 1] = 1
    for c in range(w):
        canvas[0][c] = 1
        canvas[h - 1][c] = 1

    # Bit 0 (1) = North, Bit 1 (2) = East, Bit 2 (4) = South, Bit 3 (8) = West
    for y in range(rows):
        for x in range(cols):
            val: int = int(grid_str[y][x], 16)
            py: int = y * 2 + 1
            px: int = x * 2 + 1

            # Fully closed cells (0xF) form the central "42" pattern
            if val == 0xF:
                canvas[py][px] = 2

            north: bool = bool(val & 1)
            east: bool = bool(val & 2)
            south: bool = bool(val & 4)
            west: bool = bool(val & 8)

            if north:
                canvas[py - 1][px - 1] = 1
                canvas[py - 1][px] = 1
                canvas[py - 1][px + 1] = 1
            if south:
                canvas[py + 1][px - 1] = 1
                canvas[py + 1][px] = 1
                canvas[py + 1][px + 1] = 1
            if west:
                canvas[py - 1][px - 1] = 1
                canvas[py][px - 1] = 1
                canvas[py + 1][px - 1] = 1
            if east:
                canvas[py - 1][px + 1] = 1
                canvas[py][px + 1] = 1
                canvas[py + 1][px + 1] = 1

    # Solution path (when enabled) — entry/exit use (x, y) coordinates
    if show_path and path_str:
        moves: dict[str, tuple[int, int]] = {
            "N": (0, -1),
            "S": (0, 1),
            "E": (1, 0),
            "W": (-1, 0),
        }
        cur_x: int
        cur_y: int
        cur_x, cur_y = entry
        for ch in path_str:
            dx: int
            dy: int
            dx, dy = moves.get(ch, (0, 0))
            nx: int = cur_x + dx
            ny: int = cur_y + dy
            if 0 <= nx < cols and 0 <= ny < rows:
                canvas[ny * 2 + 1][nx * 2 + 1] = 3
                canvas[cur_y * 2 + 1 + dy][cur_x * 2 + 1 + dx] = 3
                cur_x, cur_y = nx, ny

    # Entry (magenta) and exit (red)
    ex: int
    ey: int
    ox: int
    oy: int
    ex, ey = entry
    ox, oy = exit_
    if 0 <= ex < cols and 0 <= ey < rows:
        canvas[ey * 2 + 1][ex * 2 + 1] = 4
    if 0 <= ox < cols and 0 <= oy < rows:
        canvas[oy * 2 + 1][ox * 2 + 1] = 5

    def color_for(code: int) -> tuple[int, int, int]:
        """Map an internal canvas element code to an RGB color tuple."""
        if code == 1:
            return wall_rgb
        if code == 2:
            return (135, 135, 140)
        if code == 3:
            return (75, 180, 255)
        if code == 4:
            return (220, 50, 200)
        if code == 5:
            return (220, 50, 50)
        return (12, 12, 14)

    lines: list[str] = []
    for y in range(0, h, 2):
        row_chars: list[str] = []
        for x in range(w):
            top_c: tuple[int, int, int] = color_for(canvas[y][x])
            bot_c: tuple[int, int, int] = (
                color_for(canvas[y + 1][x]) if y + 1 < h else top_c
            )
            row_chars.append(f"{fg_rgb(*top_c)}{bg_rgb(*bot_c)}▀▀{RESET}")
        lines.append("".join(row_chars))
    return "\n".join(lines)


def run_cli(
    grid_str: list[str],
    entry: tuple[int, int],
    exit_: tuple[int, int],
    path_str: str,
    regenerate_fn: Optional[
        Callable[[], tuple[list[str], tuple[int, int], tuple[int, int], str]]
    ] = None,
    initial_msg: str = ""
) -> None:
    """Run the interactive terminal menu for viewing and customizing the maze.

    Args:
        grid_str: Initial maze rows as hexadecimal strings.
        entry: Entry cell coordinates as ``(x, y)``.
        exit_: Exit cell coordinates as ``(x, y)``.
        path_str: Solution path string made of ``N``, ``S``, ``E``, and ``W``.
        regenerate_fn: Optional callback returning fresh ``(grid_str, entry,
        exit_, path_str)``.
        initial_msg: Optional message shown below the maze on the first
        draw only (e.g. a warning from the generator). Empty by default.
    """
    show_path: bool = False
    palette_idx: int = 0
    status_msg: str = initial_msg

    while True:
        clear_screen()
        print(
            render_maze(
                grid_str,
                entry,
                exit_,
                path_str,
                show_path,
                WALL_PALETTES[palette_idx],
            )
        )
        if status_msg:
            print(f"\n{status_msg}")
            status_msg = ""
        print("\n=== A-Maze-ing ===")
        print("1. Re-generate a new maze")
        print("2. Show / Hide the shortest path")
        print("3. Rotate the wall colours")
        print("4. Quit")

        try:
            choice: str = input("\nChoice? (1-4): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "1":
            if callable(regenerate_fn):
                grid_str, entry, exit_, path_str = regenerate_fn()
                show_path = False
                status_msg = "New maze generated."
            else:
                status_msg = ("Hook up your partner's generator function to " +
                              "regenerate a new maze.")
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            palette_idx = (palette_idx + 1) % len(WALL_PALETTES)
        elif choice == "4":
            break
        else:
            status_msg = "Invalid choice. Enter 1-4."


if __name__ == "__main__":
    maze_file: str = sys.argv[1] if len(sys.argv) > 1 else "maze.txt"
    loaded_grid: list[str]
    loaded_entry: tuple[int, int]
    loaded_exit: tuple[int, int]
    loaded_path: str
    (
        loaded_grid,
        loaded_entry,
        loaded_exit,
        loaded_path,
    ) = load_maze_file(maze_file)
    run_cli(
        loaded_grid,
        loaded_entry,
        loaded_exit,
        loaded_path,
        regenerate_fn=lambda: load_maze_file(maze_file),
    )
