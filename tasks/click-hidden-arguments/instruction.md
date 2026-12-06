# Support `hidden=True` for `click.Argument`

You are working in the repository of **Click 8.1.8** (pallets/click), located
at `/app/repo`. Baseline commit:
`934813e4d421071a1b3db3973c02fe2721359a6e`.

## Feature request

Options can already be hidden from help output with `hidden=True`, but
arguments cannot. Real CLIs need this for internal/legacy positional
parameters that must still be accepted on the command line but should not be
advertised in `--help` (for example a deprecated positional kept for
backwards compatibility). Add support for a `hidden` flag on
`click.Argument`, mirroring the existing option behaviour.

## Required behaviour

- `click.Argument` accepts a `hidden` keyword argument, default `False`:
  `click.Argument(["target"], hidden=True)` works and
  `click.Argument(["target"]).hidden` is `False`.
- The `@click.argument("target", hidden=True)` decorator forwards the flag
  correctly.
- A hidden argument is **excluded from the usage synopsis**: when a command
  has `@click.argument("target", hidden=True)` and
  `@click.argument("dest")`, running `mycmd --help` shows a usage line that
  contains `DEST` but does not contain `TARGET` (the metavar is the upper
  case argument name).
- A hidden argument still works at invocation time: passing the positional
  value normally binds it to the parameter (required arguments must still be
  provided).
- Non-hidden arguments keep behaving exactly as before: they appear in the
  usage line and in help/error messages.
- Hidden arguments are still validated like normal arguments (a missing
  required hidden argument still produces a "Missing argument" error).

## Constraints

- Implement in `src/click/core.py`, following the pattern used by `Option`
  for its `hidden` attribute.
- Do not change the behaviour of any existing public API.
- The existing test suite must keep passing:
  `pytest tests/test_arguments.py tests/test_basic.py tests/test_formatting.py`
