# Add `click.truncate()` — string truncation helper

You are working in the repository of **Click 8.1.8** (pallets/click), located
at `/app/repo`. Baseline commit:
`934813e4d421071a1b3db3973c02fe2721359a6e`.

## Feature request

Click renders progress bars, status lines and tabular output in terminals of
fixed width. Today, CLI authors who want to keep long values (paths, URLs,
names) inside a column must hand-roll truncation — and usually get it wrong
when the ellipsis itself is wider than the column. Add a new public utility
function `click.truncate()` that truncates a string to an exact maximum
length, reserving room for an ellipsis.

## Required behaviour

`click.truncate(s, max_length, ellipsis="…") -> str`:

- If `len(s) <= max_length`, return `s` unchanged.
- Otherwise return `s[: max_length - len(ellipsis)] + ellipsis`, so the
  result is **exactly** `max_length` characters long:
  - `truncate("hello world", 8) == "hello w…"`
  - `truncate("hello world", 5, ellipsis="...") == "he..."`
  - `truncate("hello", 10) == "hello"`
- Length is measured in **characters** (Unicode code points), not bytes:
  `truncate("héllo wörld", 6) == "héllo…"`.
- If `max_length < len(ellipsis)`, raise `ValueError`:
  `truncate("abc", 0)` and `truncate("abc", 2, ellipsis="...")` both raise.
- The default ellipsis is the single-character `"…"` (U+2026).

## Constraints

- Implement the function in `src/click/utils.py` and export it as
  `click.truncate` from the `click` package.
- Match the module's existing code style: fully type-annotated signature and
  a docstring consistent with neighbouring functions.
- Do not change the behaviour of any existing public API.
- The existing test suite must keep passing:
  `pytest tests/test_utils.py tests/test_basic.py`
