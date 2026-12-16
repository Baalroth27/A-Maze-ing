from mazegen.generator import E, S, N, W, MazeGenerator
import pytest


def test_open_wall_east() -> None:
    gen = MazeGenerator(2, 2, (0, 0), (1, 1))
    gen._open_wall(0, 0, E)
    assert gen.to_hex_lines() == ["D7", "FF"]


def test_open_wall_south() -> None:
    gen = MazeGenerator(2, 2, (0, 0), (1, 1))
    gen._open_wall(0, 0, S)
    assert gen.to_hex_lines() == ["BF", "EF"]


def test_open_border_wall_raises() -> None:
    gen = MazeGenerator(2, 2, (0, 0), (1, 1))
    with pytest.raises(ValueError):
        gen._open_wall(0, 0, N)


def test_carve_makes_a_tree() -> None:
    gen = MazeGenerator(30, 25, (0, 0), (1, 1), seed=42069)
    gen.generate()
    assert gen.has_42
    open_sides = sum(
        4 - bin(cell).count("1")
        for row in gen.grid
        for cell in row
    )
    assert open_sides // 2 == (gen.height * gen.width) - 1 - len(gen.blocked)


def test_solve_walks_to_exit() -> None:
    gen = MazeGenerator(30, 25, (0, 0), (9, 5), seed=42069)
    gen.generate()
    path = gen.solve()
    x, y = gen.entry
    for letter in path:
        if letter == "N":
            assert (gen.grid[y][x] & (1 << N)) == 0
            y -= 1
        elif letter == "E":
            assert (gen.grid[y][x] & (1 << E)) == 0
            x += 1
        elif letter == "S":
            assert (gen.grid[y][x] & (1 << S)) == 0
            y += 1
        elif letter == "W":
            assert (gen.grid[y][x] & (1 << W)) == 0
            x -= 1
        else:
            raise AssertionError(f"Invalid letter {letter}")
    assert (x, y) == gen.exit


def test_makes_3x3_detects_room() -> None:
    gen = MazeGenerator(3, 3, (0, 0), (2, 2))
    for y in range(3):
        for x in range(3):
            if x < 2 and (x, y) != (1, 1):
                gen._open_wall(x, y, E)
            if y < 2:
                gen._open_wall(x, y, S)
    assert gen._makes_3x3(1, 1, E)        # the one wall left closed
    assert gen.grid[1][1] & (1 << E)      # and the grid was restored
