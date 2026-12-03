from mazegen.generator import E, S, N, MazeGenerator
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
    gen = MazeGenerator(10, 6, (0, 0), (9, 5), seed=42069)
    gen.generate()
    open_sides = sum(
        4 - bin(cell).count("1")
        for row in gen.grid
        for cell in row
    )
    assert open_sides // 2 == (gen.height * gen.width) - 1
