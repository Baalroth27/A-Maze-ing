from mazegen import MazeGenerator

gen = MazeGenerator(30, 25, (0, 0), (15, 24), seed=41)
gen.generate()
print("\n".join(gen.to_hex_lines()))
