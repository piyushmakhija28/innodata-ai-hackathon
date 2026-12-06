# Add `click.format_size()` — human-readable byte-size formatter

You are working in the repository of **Click 8.1.8** (pallets/click), located
at `/app/repo`. Baseline commit:
`934813e4d421071a1b3db3973c02fe2721359a6e`.

## Feature request

Click helps CLI authors display friendly output, but today there is no
helper for showing file sizes. Tools built on Click (backup tools, download
managers, disk usage reports) all re-implement the same formatting logic, and
they do it inconsistently. Add a new public utility function
`click.format_size()` so the ecosystem gets one consistent, well-tested
implementation.

## Required behaviour

`click.format_size(num_bytes, binary_units=False) -> str`:

- Uses **decimal** units (powers of 1000) by default: `B`, `kB`, `MB`, `GB`,
  `TB`, `PB`, `EB`.
- If `binary_units=True`, uses **binary** units (powers of 1024): `B`, `KiB`,
  `MiB`, `GiB`, `TiB`, `PiB`, `EiB`.
- Values below the first unit threshold render as an integer number of bytes:
  `format_size(0) == "0 B"`, `format_size(999) == "999 B"`.
- Otherwise pick the largest unit whose value is >= 1 and render with at most
  **one decimal place**, dropping a trailing `.0`:
  - `format_size(1000) == "1 kB"`
  - `format_size(1500000) == "1.5 MB"`
  - `format_size(1024, binary_units=True) == "1 KiB"`
  - `format_size(1536, binary_units=True) == "1.5 KiB"`
- Values larger than the largest unit keep the largest unit suffix.
- A negative `num_bytes` raises `ValueError`.

## Constraints

- Implement the function in `src/click/utils.py` and make it importable as
  `click.format_size` (export it from the `click` package, alongside
  `format_filename`).
- Match the module's existing code style: fully type-annotated signature and
  a reStructuredText docstring consistent with neighbouring functions.
- Do not change the behaviour of any existing public API.
- The existing test suite must keep passing:
  `pytest tests/test_utils.py tests/test_basic.py`
