from dataclasses import dataclass
from mazegen.generator import Coord


REQUIRED: frozenset[str] = frozenset(
    {"WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT"}
)
OPTIONAL: frozenset[str] = frozenset({"SEED"})
ALLOWED: frozenset[str] = REQUIRED | OPTIONAL


@dataclass
class Config:
    """Validated settings from the config file."""

    width: int
    height: int
    entry: Coord
    exit: Coord
    output_file: str
    perfect: bool
    seed: int | None = None  # optional key


def read_config(path: str) -> dict[str, str]:
    """Read a KEY=VALUE config file into a dict of raw strings.

    Raises:
        OSError: if the file can't be opened.
        ValueError: on a malformed line, empty key or duplicate key.
    """
    result: dict[str, str] = {}
    with open(path) as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(f"Line {line_no}: expected KEY=VALUE, "
                                 f"got {line!r}")
            key, _, value = line.partition("=")
            key = key.strip().upper()
            value = value.strip()
            if not key:
                raise ValueError(f"Line {line_no}: empty KEY")
            if key in result:
                raise ValueError(f"Line {line_no}: duplicate Key")
            result[key] = value
    return result


def _parse_int(key: str, value: str) -> int:
    """Convert a config value to an int.

    Args:
        key: Config key the value belongs to, used in error messages.
        value: Raw string from the config file.

    Returns:
        The value as an int.

    Raises:
        ValueError: If the value is not a valid integer.
    """
    try:
        return int(value)
    except ValueError as e:
        raise ValueError(f"{key}: expected an integer, got {value!r}") from e


def _parse_coord(key: str, value: str) -> Coord:
    """Convert an "x,y" config value to a coordinate tuple.

    Args:
        key: Config key the value belongs to, used in error messages.
        value: Raw string from the config file, e.g. "0,0".

    Returns:
        The coordinate as (x, y).

    Raises:
        ValueError: If the value is not two comma-separated integers.
    """
    parts = value.split(",")
    if len(parts) != 2:
        raise ValueError(f"{key}: expected int, int, got {value!r}")
    try:
        return (_parse_int(key, parts[0]), _parse_int(key, parts[1]))
    except ValueError as e:
        raise ValueError(f"{key}: expected (int, int), got {value!r}") from e


def _parse_bool(key: str, value: str) -> bool:
    """Convert a True/False config value to a bool (case-insensitive).

    Args:
        key: Config key the value belongs to, used in error messages.
        value: Raw string from the config file.

    Returns:
        True or False.

    Raises:
        ValueError: If the value is neither "true" nor "false".
    """
    v = value.lower()
    if v == "true":
        return True
    if v == "false":
        return False
    raise ValueError(f"{key}: expected True/False, got {value!r}")


def validate_config(raw: dict[str, str]) -> Config:
    """Validate raw config strings and convert them into a Config.

    Raises:
        ValueError: if missing, unknown or invalid keys
    """
    missing = REQUIRED - raw.keys()
    unknown = raw.keys() - ALLOWED
    problems: list[str] = []
    if unknown:
        problems.append(f"Unknown keys: {', '.join(sorted(unknown))}")
    if missing:
        problems.append(f"Missing keys: {', '.join(sorted(missing))}")
    if problems:
        raise ValueError("; ".join(problems))
    width = _parse_int("WIDTH", raw["WIDTH"])
    height = _parse_int("HEIGHT", raw["HEIGHT"])
    if width < 1 or height < 1:
        raise ValueError("WIDTH and HEIGHT must be at least 1, "
                         f"got {width}x{height}")
    entry = _parse_coord("ENTRY", raw["ENTRY"])
    exit_pos = _parse_coord("EXIT", raw["EXIT"])
    for key, (x, y) in (("ENTRY", entry), ("EXIT", exit_pos)):
        if not 0 <= x < width or not 0 <= y < height:
            raise ValueError(f"{key} ({x}, {y}) "
                             f"is outside the {width}x{height} maze")
    if entry == exit_pos:
        raise ValueError("ENTRY cannot have the same coordinates as EXIT")
    output_file = raw["OUTPUT_FILE"]
    if not output_file:
        raise ValueError("OUTPUT_FILE cannot be empty")
    perfect = _parse_bool("PERFECT", raw["PERFECT"])
    seed_raw = raw.get("SEED")
    seed = _parse_int("SEED", seed_raw) if seed_raw is not None else None
    return Config(width, height, entry, exit_pos, output_file, perfect, seed)
