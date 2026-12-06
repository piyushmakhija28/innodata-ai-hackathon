# Add a `ByteSize` parameter type to Click

You are working in the repository of **Click 8.1.8** (pallets/click), located
at `/app/repo`. Baseline commit:
`934813e4d421071a1b3db3973c02fe2721359a6e`.

## Feature request

CLI tools constantly take sizes as options and arguments — `--max-upload`,
`--disk-limit`, `--cache-size`. Making every user write `1536000000` is
hostile; users write `1.5GB`. Click has parameter types for numbers, UUIDs
and paths, but nothing for byte sizes. Add a new `ByteSize` parameter type
that converts human-readable byte sizes into an integer number of bytes.

## Required behaviour

`click.types.ByteSize` (a `click.ParamType` subclass, also exported as
`click.ByteSize`):

- `name` attribute is `"byte size"`; `repr`/help shows it like other types.
- `convert()` accepts:
  - a Python `int` — returned unchanged;
  - a string like `"512"`, `"1.5GB"`, `"3 kb"`, `"4 MiB"`, `"2TB"`.
- Units, case-insensitive, with optional whitespace between number and unit:
  - Decimal (powers of 1000): `B`, `kB`, `MB`, `GB`, `TB`, `PB`, `EB`
  - Binary (powers of 1024): `KiB`, `MiB`, `GiB`, `TiB`, `PiB`, `EiB`
  - A missing unit means bytes.
- The result is an `int` (the fractional part is rounded):
  `convert("1.5GB") == 1500000000`, `convert("1.5 GiB") == 1610612736`,
  `convert("512") == 512`.
- Invalid values — non-numeric text, unknown units (`"1 TiB"` with a
  lowercase `i` typo like `"1 tib"` is valid, but `"1 XB"` is not), negative
  numbers, or strings with extra tokens — must fail through
  `self.fail(...)` so the CLI reports
  `Invalid value for ...` and exits with code 2.
- The type takes a `strict` keyword: `ByteSize(strict=True)` rejects values
  without a unit suffix (`"512"` fails, `"512 B"` passes). Default
  `strict=False`.
- `to_info_dict()` must include the `strict` flag.

## Constraints

- Implement in `src/click/types.py`, following the structure of the
  neighbouring parameter types, and export the class from the `click`
  package as `click.ByteSize`.
- Do not change the behaviour of any existing public API.
- The existing test suite must keep passing:
  `pytest tests/test_types.py tests/test_basic.py`
