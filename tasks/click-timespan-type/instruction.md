# Add a `TimeSpan` parameter type to Click

You are working in the repository of **Click 8.1.8** (pallets/click), located
at `/app/repo`. Baseline commit:
`934813e4d421071a1b3db3973c02fe2721359a6e`.

## Feature request

CLI tools for backups, rate limiting, schedulers and monitoring all need
duration options: `--interval 30s`, `--timeout 1h30m`, `--retention 7d`.
Today users must compute seconds by hand and tools accept only raw integers.
Add a new `TimeSpan` parameter type that converts human-readable durations
into an integer number of seconds.

## Required behaviour

`click.types.TimeSpan` (a `click.ParamType` subclass, also exported as
`click.TimeSpan`):

- `name` attribute is `"time span"`.
- `convert()` accepts a Python `int` (returned unchanged, interpreted as
  seconds) or a string composed of one or more `<number><unit>` chunks:
  - units: `s` (seconds), `m` (minutes), `h` (hours), `d` (days) —
    case-insensitive;
  - chunks may be combined in any order: `"1h30m"`, `"30m1h"`, `"2d12h"`;
  - whitespace is allowed between and inside chunks: `"1h 30m"`, `"1.5 h"`;
  - fractional numbers are allowed: `"1.5h"` → 5400, `"90.6s"` → 91
    (rounded to the nearest whole second),
- The converted value is an `int`:
  `convert("1h30m") == 5400`, `convert("90s") == 90`,
  `convert("1d") == 86400`, `convert("0s") == 0`.
- Invalid values fail through `self.fail(...)` producing the standard
  `Invalid value for ...` CLI error (exit code 2). Invalid means: empty
  string, a bare number without a unit (`"300"`), unknown units
  (`"1w"`, `"1x"`), negative numbers, or anything non-numeric.
- Whitespace-only strings are invalid.

## Constraints

- Implement in `src/click/types.py`, following the structure of the
  neighbouring parameter types, and export the class from the `click`
  package as `click.TimeSpan`.
- Do not change the behaviour of any existing public API.
- The existing test suite must keep passing:
  `pytest tests/test_types.py tests/test_basic.py`
