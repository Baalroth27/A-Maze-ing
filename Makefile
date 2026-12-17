PYTHON = python3
CONFIG = config.txt

.PHONY: install run debug clean lin lint-strict

install:
	$(PYTHON) -m pip install flake8 mypy pytest build

run:
	$(PYTHON) a_maze_ing.py $(CONFIG)

debug:
	$(PYTHON) -m pdb a_maze_ing.py $(CONFIG)

clean:
	find . -type d \( -name "__pycache__" -o -name ".mypy_cache" -o -name ".pytest_cache" -o -name "bad_configs" \) -prune -exec rm -rf {} +
	rm -rf build dist *.egg-inf

lint:
	flake8 . --exclude=.venv
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports \
		--disallow-untyped-defs --check-untyped-defs --exclude .venv

lint-strict:
	flake8 . --exclude=.venv
	mypy . --strict --exclude .venv