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
    maze = MazeGenerator(30, 25, (0, 0), (29, 24), seed=43, perfect=False)
    maze.generate()
    write_output_file("maze.txt", maze)


if __name__ == "__main__":
    main()
