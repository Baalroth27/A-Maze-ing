from mazegen import MazeGenerator

gen = MazeGenerator(10, 6, (0, 0), (9, 5), seed=41)
gen.generate()
print("\n".join(gen.to_hex_lines()))
