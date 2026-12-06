ID = "click-format-size"
TITLE = "Add click.format_size() human-readable byte-size formatter"
DIFFICULTY = "easy"
CATEGORY = "feature-development"
TAGS = ["python", "utility", "formatting"]
REGRESSION_TESTS = ["tests/test_utils.py", "tests/test_basic.py"]

EDITS = [
    {
        "file": "src/click/utils.py",
        "position": "before",
        "anchor": "def format_filename(",
        "payload": '''\
def format_size(num_bytes: int, binary_units: bool = False) -> str:
    """Format a size in bytes as a human-readable string.

    By default decimal units (powers of 1000) are used: ``B``, ``kB``,
    ``MB``, ``GB``, ``TB``, ``PB``, ``EB``. If ``binary_units`` is true,
    binary units (powers of 1024) are used instead: ``B``, ``KiB``,
    ``MiB``, ``GiB``, ``TiB``, ``PiB``, ``EiB``.

    Values below the first unit threshold are rendered as an integer
    number of bytes. Larger values are rendered with at most one decimal
    place; a trailing ``.0`` is removed. Values beyond the largest unit
    keep the largest unit suffix.

    :param num_bytes: the size in bytes (non-negative).
    :param binary_units: use binary (1024-based) units instead of decimal.
    :raises ValueError: if ``num_bytes`` is negative.

    .. versionadded:: 8.1.9
    """
    if num_bytes < 0:
        raise ValueError("num_bytes must be non-negative")

    if binary_units:
        units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")
        base = 1024.0
    else:
        units = ("B", "kB", "MB", "GB", "TB", "PB", "EB")
        base = 1000.0

    value = float(num_bytes)
    unit_index = 0
    while value >= base and unit_index < len(units) - 1:
        value /= base
        unit_index += 1

    if unit_index == 0:
        return f"{int(num_bytes)} B"

    text = f"{value:.1f}"
    if text.endswith(".0"):
        text = text[:-2]
    return f"{text} {units[unit_index]}"


''',
    },
    {
        "file": "src/click/__init__.py",
        "position": "after",
        "anchor": "from .utils import format_filename as format_filename",
        "payload": "from .utils import format_size as format_size",
    },
]
