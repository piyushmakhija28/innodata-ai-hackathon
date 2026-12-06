ID = "click-timespan-type"
TITLE = "Add a TimeSpan parameter type for durations like 1h30m"
DIFFICULTY = "medium"
CATEGORY = "feature-development"
TAGS = ["python", "parameter-type", "cli"]
REGRESSION_TESTS = ["tests/test_types.py", "tests/test_basic.py"]

EDITS = [
    {
        "file": "src/click/types.py",
        "position": "after",
        "anchor": "import os",
        "payload": "import re",
    },
    {
        "file": "src/click/types.py",
        "position": "before",
        "anchor": "class Path(ParamType):",
        "payload": '''\
class TimeSpan(ParamType):
    """The ``TimeSpan`` type converts human-readable durations such as
    ``90s``, ``15m``, ``1h30m`` or ``2d`` into a number of seconds.

    Supported units are ``s`` (seconds), ``m`` (minutes), ``h`` (hours)
    and ``d`` (days). Units are case-insensitive and may be combined in
    any order; each chunk contributes its value in seconds. Whitespace
    is allowed between chunks. Fractional numbers are allowed and the
    total is rounded to the nearest whole second.

    .. versionadded:: 8.1.9
    """

    name = "time span"

    _UNITS = {
        "s": 1,
        "m": 60,
        "h": 3600,
        "d": 86400,
    }

    def convert(
        self,
        value: t.Any,
        param: t.Optional["Parameter"],
        ctx: t.Optional["Context"],
    ) -> t.Any:
        if isinstance(value, bool):
            self.fail(f"{value!r} is not a valid time span", param, ctx)
        if isinstance(value, int):
            return value

        text = value.strip() if isinstance(value, str) else value
        if not isinstance(text, str) or not text:
            self.fail(f"{value!r} is not a valid time span", param, ctx)

        if re.fullmatch(
            r"(?:\\d+(?:\\.\\d+)?\\s*[smhd]\\s*)+", text, flags=re.IGNORECASE
        ) is None:
            self.fail(f"{value!r} is not a valid time span", param, ctx)

        total_seconds = 0.0
        for number_text, unit in re.findall(
            r"(\\d+(?:\\.\\d+)?)\\s*([smhd])", text, flags=re.IGNORECASE
        ):
            total_seconds += float(number_text) * self._UNITS[unit.lower()]

        return int(round(total_seconds))


''',
    },
    {
        "file": "src/click/__init__.py",
        "position": "after",
        "anchor": "from .types import BOOL as BOOL",
        "payload": "from .types import TimeSpan as TimeSpan",
    },
]
