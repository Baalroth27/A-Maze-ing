import sys

from config import read_config, validate_config
from mazegen.generator import MazeGenerator


def write_output_file(path: str, maze: MazeGenerator) -> None:
    """Write the maze to a file in the format expected by A-Maze-ing."""
    lines = maze.to_hex_lines()
    ex, ey = maze.entry
    xx, xy = maze.exit
    lines += ["", f"{ex},{ey}", f"{xx},{xy}", maze.solve()]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py <config path>")
        sys.exit(1)
    try:
        raw = read_config(sys.argv[1])
        cfg = validate_config(raw)
        maze = MazeGenerator(cfg.width, cfg.height, cfg.entry, cfg.exit,
                             cfg.perfect, cfg.seed)
        maze.generate()
        if cfg.entry in maze.blocked or cfg.exit in maze.blocked:
            raise ValueError("ENTRY and EXIT cannot be inside the 42 pattern")
        if not maze.has_42:
            print("Maze too small to fit the 42 patter. Skipping")
        write_output_file(cfg.output_file, maze)
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
