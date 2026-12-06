ID = "click-truncate"
TITLE = "Add click.truncate() width-aware string truncation helper"
DIFFICULTY = "easy"
CATEGORY = "feature-development"
TAGS = ["python", "utility", "text"]
REGRESSION_TESTS = ["tests/test_utils.py", "tests/test_basic.py"]

EDITS = [
    {
        "file": "src/click/utils.py",
        "position": "before",
        "anchor": "def format_filename(",
        "payload": '''\
def truncate(s: str, max_length: int, ellipsis: str = "…") -> str:
    """Truncate a string to a maximum length.

    If ``s`` is longer than ``max_length`` characters, it is cut short and
    ``ellipsis`` is appended so that the returned string is exactly
    ``max_length`` characters long. Otherwise ``s`` is returned unchanged.

    :param s: the string to truncate.
    :param max_length: the maximum length of the returned string, in
        characters (not bytes or display cells).
    :param ellipsis: the marker appended to truncated strings.
    :raises ValueError: if ``max_length`` is smaller than the length of
        ``ellipsis``.

    .. versionadded:: 8.1.9
    """
    if max_length < len(ellipsis):
        raise ValueError(
            "max_length must be at least the length of ellipsis"
        )
    if len(s) <= max_length:
        return s
    return s[: max_length - len(ellipsis)] + ellipsis


''',
    },
    {
        "file": "src/click/__init__.py",
        "position": "after",
        "anchor": "from .utils import format_filename as format_filename",
        "payload": "from .utils import truncate as truncate",
    },
]
