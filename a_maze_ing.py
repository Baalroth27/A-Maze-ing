import sys

from config import read_config, validate_config
from mazegen.generator import MazeGenerator, Coord
from visualizer import run_cli


def write_output_file(path: str, maze: MazeGenerator) -> None:
    """Write the maze to a file in the format expected by A-Maze-ing."""
    lines = maze.to_hex_lines()
    ex, ey = maze.entry
    xx, xy = maze.exit
    lines += ["", f"{ex},{ey}", f"{xx},{xy}", maze.solve()]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    """Run A-Maze-ing: read the config, generate the maze, and display it.

    Reads the config file given as the only command-line argument,
    generates the maze, writes it to OUTPUT_FILE and starts the
    interactive display.

    Exits with status 1 and an error message on stderr if the arguments,
    the config file or the output file are invalid.
    """
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py <config path>", file=sys.stderr)
        sys.exit(1)
    try:
        raw = read_config(sys.argv[1])
        cfg = validate_config(raw)
        maze = MazeGenerator(cfg.width, cfg.height, cfg.entry, cfg.exit,
                             cfg.perfect, cfg.seed)

        def regenerate() -> tuple[list[str], Coord, Coord, str]:
            """Generate a new maze, rewrite the output file and return it.

            Returns:
                The rows, entry, exit and shortest path for the display.
            """
            maze.generate()
            write_output_file(cfg.output_file, maze)
            return maze.to_hex_lines(), maze.entry, maze.exit, maze.solve()
        maze.generate()
        if cfg.entry in maze.blocked or cfg.exit in maze.blocked:
            raise ValueError("ENTRY and EXIT cannot be inside the 42 pattern")
        msg = "" if maze.has_42 else "Maze too small to fit the 42 pattern"
        write_output_file(cfg.output_file, maze)
        run_cli(
            grid_str=maze.to_hex_lines(),
            entry=maze.entry,
            exit_=maze.exit,
            path_str=maze.solve(),
            regenerate_fn=regenerate,
            initial_msg=msg,
        )
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
