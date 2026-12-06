# Prototype Brief — Coding Task Factory
**Innodata AI Hackathon · Challenge 1 · Automated feature-development task generation for AI coding systems**

---

## The problem

Evaluating AI coding systems needs a steady supply of realistic feature-development tasks. Hand-writing them doesn't scale, leaks into training data, and rarely ships with the one thing that makes them trustworthy: a **reference implementation plus tests that both detect the missing feature and protect existing behaviour**.

## The prototype in one sentence

A **spec-driven patch-synthesis pipeline** that turns small declarative feature specs into fully validated, containerized Harbor v0.25.x task packages — automatically, deterministically, and only after the spec survives two-sided validation.

## How it works (one cycle per task)

```
feature spec (3 files)                     ┌── VALIDATION GATE ──┐
  spec.py         anchor-based edits       │ reference impl must │
  instruction.md  agent-facing requirements│  PASS feature +     │──► yes ──► Harbor task package
  test_outputs.py feature tests            │  regression tests   │            (task.toml, instruction.md,
                                           │ pristine baseline   │             environment/, solution/,
git archive snapshot (pinned commit) ──►   │  must FAIL the      │             tests/ → reward)
apply edits ──► difflib ──► reference patch│  feature tests      │──► no ──► spec rejected
```

- **Edits are anchor-based and asserted unique** — a spec whose anchor drifts fails loudly instead of producing a broken task.
- **Snapshots come from `git archive`** — canonical LF, byte-exact, so the patch applies identically everywhere (no CRLF drift).
- **The patch is the reference implementation** — shipped inside `solution/solve.sh` and applied by the official Harbor `oracle` agent.

## What it produced (pallets/click @ 8.1.8, commit `934813e4…`)

| Task | Feature | Difficulty |
|------|---------|-----------|
| `click-format-size` | `click.format_size()` human-readable sizes | easy |
| `click-truncate` | `click.truncate()` exact-width truncation | easy |
| `click-bytesize-type` | `ByteSize` parameter type (`1.5GB` → int) | medium |
| `click-timespan-type` | `TimeSpan` parameter type (`1h30m` → seconds) | medium |
| `click-hidden-arguments` | `hidden=True` for arguments | medium |

Each package identifies its starting repository version in three places (instruction, `task.toml` tags, `manifest.json`), runs its verifier inside the container, and writes the reward to `/logs/verifier/reward.txt` per the Harbor interface.

## Proof it works (all reproducible from the repo)

| Check | Result |
|-------|--------|
| Official **Harbor CLI v0.25.0** end-to-end (`nop` / `oracle` agents) | **10/10 trials** — unsolved reward 0, solved reward 1 |
| Official **Harbor JSON Schema** validation of every `task.toml` | **5/5 valid** |
| **Mutation testing** — 3 subtly-wrong implementations (wrong base units, binary-as-decimal, dropped filter) | **3/3 caught** by the verifier |
| **Full upstream test suite** with reference applied (beyond the regression subset) | **628 passed, 0 failures** |
| **Independent implementation check** — fresh code written from the instruction alone | feature tests pass (22/22, 14/14) → requirements achievable, tests not overfitted |
| **Determinism** — regenerate the whole factory output | byte-identical (37/37 files) |
| Docker harness (independent of Harbor) | 5/5 tasks PASS both phases |

## Why it is reusable (not five one-off tasks)

Adding task #6 to any repository is **authoring work, not engineering work**: one spec directory — `spec.py` (edits) + `instruction.md` + `test_outputs.py`. The generator, validation gate, patch synthesizer, Harbor emitter, and Docker/harbor validators are shared. Difficulty ladders come from the same spec format.

## Engineering findings baked into the pipeline

- click 8.1.8's conftest is incompatible with pytest ≥ 9 → **pytest pinned to 8.3.4** in every environment.
- Windows line endings neutralized at the source: snapshots are LF-canonical, all shell scripts written with LF.
- The validation gate rejects broken specs before they can ship — a broken reference implementation can never become a task package.

## Honest scope

Five validated tasks is a prototype-scale catalog; the marginal cost of the next task is a spec, not code. The visual chart styles for Challenge 2, difficulty ladders, and additional repositories (zod, jsoncpp) follow the identical path.
