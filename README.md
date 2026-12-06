# Innodata AI Hackathon — Evaluation Task Generation (Full Prototype)

Two complete, validated pipelines built in this repository:

| # | Challenge | Deliverable | Status |
|---|-----------|-------------|--------|
| 1 | Automated feature-development task generation for AI coding systems (Harbor v0.25.x) | `pipeline/` + 5 validated Harbor task packages in `tasks/` | ✅ 5/5 docker-validated |
| 2 | Visual-understanding benchmark with verifiable answers | `pipeline/visual/` + 60-task chart-understanding dataset in `datasets/` | ✅ ground-truth verified |

Baseline repository (compulsory list): **pallets/click** pinned at
`934813e4d421071a1b3db3973c02fe2721359a6e` (click 8.1.8) in `repos/click`.

---

## Challenge 1 — Harbor task-generation pipeline

### Strategy: spec-driven patch synthesis

```
pipeline/specs/<task-id>/
├── spec.py            # metadata + anchor-based edit program (reference implementation)
├── instruction.md     # feature requirements given to the agent
└── test_outputs.py    # feature tests (fail on baseline, pass on reference)

pipeline/generate_tasks.py      # generator + local two-sided validation
pipeline/validate_tasks.py      # docker validation harness (Harbor trial emulation)
tasks/<task-id>/                # emitted Harbor task packages
```

The generator, for every spec:

1. Extracts a pristine baseline snapshot via `git archive` (canonical LF,
   byte-exact reproducibility).
2. Applies the anchor-based edits → synthesizes a unified diff
   (the **reference implementation patch**).
3. **Two-sided validation before emitting:**
   - reference implementation must PASS feature tests + repo regression subset;
   - pristine baseline must FAIL the feature tests (tests detect the gap).
4. Emits a Harbor task package:

```
tasks/click-format-size/
├── task.toml              # schema, metadata (baseline commit in tags), timeouts
├── instruction.md         # requirements; identifies starting repo version
├── environment/
│   ├── Dockerfile         # python:3.11-slim + pytest pinned + repo snapshot
│   └── repo.tar.gz        # baseline snapshot (self-contained, no network needed)
├── solution/solve.sh      # applies the reference patch (patch -p1)
├── tests/
│   ├── test.sh            # verifier → /logs/verifier/reward.txt
│   └── test_outputs.py    # feature tests
└── manifest.json          # provenance + validation evidence
```

### Generated tasks (all validated)

| Task | Feature | Difficulty | Regression subset |
|------|---------|-----------|-------------------|
| `click-format-size` | `click.format_size()` human-readable sizes | easy | test_utils, test_basic |
| `click-truncate` | `click.truncate()` width-aware truncation | easy | test_utils, test_basic |
| `click-bytesize-type` | `ByteSize` ParamType (`1.5GB` → int) | medium | test_types, test_basic |
| `click-timespan-type` | `TimeSpan` ParamType (`1h30m` → seconds) | medium | test_types, test_basic |
| `click-hidden-arguments` | `hidden=True` for arguments | medium | test_arguments, test_basic, test_formatting |

### Validation evidence (docker)

`pipeline/validate_tasks.py` emulates a Harbor trial per task, twice:

- **UNSOLVED**: pristine environment + verifier → reward **0** (feature tests
  detect missing behaviour)
- **SOLVED**: reference `solve.sh` applied + verifier → reward **1**
  (implementation satisfies requirements; regression subset green)

Result: `tasks/validation-results.json` — **5/5 PASS**.

### Validation evidence (official Harbor CLI v0.25.0)

The same packages were also run end-to-end through the **official Harbor
CLI v0.25.0** (the exact version required by the brief), using the built-in
agents:

```bash
harbor run -p tasks/<task-id> -a nop    -e docker --yes   # expect reward 0
harbor run -p tasks/<task-id> -a oracle -e docker --yes   # expect reward 1
```

**Result: 10/10 trials PASS** — every task scored 0 unsolved and 1 solved
(`docs/evidence/harbor-trials.json`, with sample verifier logs in
`docs/evidence/sample-verifier-log-*.log`).

Beyond the curated regression subset, the **entire upstream click test
suite** was executed with the reference implementation applied:
**628 passed, 0 failures** (`docs/evidence/full-suite-regression.txt`).

Additionally, every `task.toml` validates against the **official Harbor
v0.25.0 JSON Schema** (`harbor task schema`, schema_version 1.4) — 5/5
SCHEMA-VALID, checked programmatically with `jsonschema`.

> Windows note: the harbor CLI lives in `.venv-harbor/Scripts/harbor.exe`
> in this workspace; on Linux/macOS `pip install` + `harbor run ...` as-is.

Reproduce:

```bash
.venv/Scripts/python pipeline/generate_tasks.py        # regenerate + validate
.venv/Scripts/python pipeline/validate_tasks.py        # docker trials
```

### Engineering findings (documented in the Dockerfile/tests)

- click 8.1.8's conftest is incompatible with pytest ≥ 9 → pytest **pinned
  to 8.3.4** in every environment (reproducibility).
- Windows line endings are neutralized by building snapshots with
  `git archive` (LF) and writing all shell scripts with LF.

---

## Challenge 2 — chart-understanding benchmark

**Application.** AI assistants and analyst agents read rendered business
charts (dashboards, reports). Wrong readings → wrong decisions. The benchmark
measures the primitive capabilities: reading exact values, comparing series,
judging trends, aggregating, threshold counting.

**Image family.** 60 synthetic-but-realistic matplotlib charts (bar /
grouped-bar / line) rendered from seeded data tables with titles, axis
labels, gridlines and legends — the way BI tools render.

**Model-independent ground truth.** Every question is generated from the
data table used to render the image, before any model sees it.
`verify.py` recomputes each answer from the stored tables:
**60 tasks, 249 questions, 0 problems.**

Question types: `read_value` (±2%), `max_series` (exact), `compare_trend`
(exact, ≥5% real change so unambiguous), `average` (±5%), `count_above`
(exact).

**Evaluation — executed on TWO frontier models + fairness audit.**
`pipeline/visual/eval_model.py` ran both over the **full dataset (249/249
each, 0 API errors)**:

| | read_value | max_series | average | compare_trend | count_above | OVERALL |
|---|-----------|------------|---------|---------------|-------------|---------|
| gemini-3.1-flash-lite | 100% | 100% | 100% | 96% | 91% | **98.0%** |
| gemini-3.5-flash-lite | 100% | 100% | 95% | 92% | 94% | **96.4%** |
(chance floor 16.3%)

**Fairness audit:** adversarial self-review found 10 count_above items with
values within 2% of the threshold (visually ambiguous). After regenerating
thresholds with >=5% guaranteed separation and re-measuring, the counting
"weakness" collapsed (78%→94%, 81%→91%) — most of the apparent model gap was
benchmark ambiguity. Robust remaining finding: trend-direction flips on
small changes (both models). Full story: `docs/REPORT.md` §2.6.
Extension pack (pie + stacked charts, 12 tasks) in
`datasets/chart-understanding/extension/` — both models 95.8%.

Re-run on any model:

```bash
.venv/Scripts/python pipeline/visual/eval_model.py --model <model> \
    --base-url <openai-compatible-endpoint> --api-key-file <keyfile> \
    --max-tokens 4000
```

**Evaluation — actually executed.** `pipeline/visual/eval_model.py` ran
**gemini-3.5-flash-lite over the full dataset (249/249 questions, 0 API
errors)**:

| type | read_value | max_series | average | compare_trend | count_above | OVERALL |
|------|-----------|------------|---------|---------------|-------------|---------|
| accuracy | 100% | 100% | 95% | 92% | 78% | **94.4%** |
(chance floor: 16.3%)

Failure taxonomy: multi-item counting near thresholds is the weakest skill
(off-by-one errors), trend direction flips on close values, and strict
scoring exposes verbosity/format non-compliance. Full records:
`datasets/chart-understanding/results/gemini-3.5-flash-lite.json`.

---

## Reproduce from scratch (judge quick-start)

```bash
# 1. Python environment (3.12+; developed on 3.13)
python -m venv .venv
.venv/Scripts/pip install -e repos/click "pytest==8.3.4" matplotlib jsonschema   # Windows
# (Linux/macOS: .venv/bin/pip ...)

# 2. Regenerate all 5 Harbor task packages + two-sided validation (~3 min)
.venv/Scripts/python pipeline/generate_tasks.py

# 3. Docker validation harness (10 trials: unsolved=0, solved=1)
.venv/Scripts/python pipeline/validate_tasks.py

# 4. Official Harbor CLI (v0.25.0, pip install from the v0.25.0 tag)
harbor run -p tasks/click-format-size -a nop    -e docker --yes   # reward 0
harbor run -p tasks/click-format-size -a oracle -e docker --yes   # reward 1

# 5. Visual benchmark: regenerate + verify ground truth (offline)
.venv/Scripts/python pipeline/visual/generate_dataset.py --n 60
.venv/Scripts/python pipeline/visual/generate_dataset.py --verify-only
.venv/Scripts/python pipeline/visual/extend_dataset.py --verify-only

# 6. Re-run model evaluation (any OpenAI-compatible vision endpoint)
.venv/Scripts/python pipeline/visual/eval_model.py --model gemini-3.1-flash-lite     --base-url https://generativelanguage.googleapis.com/v1beta/openai     --api-key-file path/to/key --max-tokens 4000
```

Everything is deterministic: the coding-task pipeline is byte-identical on
regeneration (verified), the visual dataset is seeded, and pytest is pinned
(8.3.4) because click 8.1.8's conftest is incompatible with pytest >= 9.

## Repository layout

```
repos/click/                  baseline clone (pinned 8.1.8)
pipeline/                     challenge-1 generator + validator
pipeline/specs/               5 feature specs (the reusable strategy)
pipeline/visual/              challenge-2 dataset generator + eval harness
tasks/                        5 Harbor task packages + validation results
datasets/chart-understanding/ 60 images, questions, data tables, manifest
docs/                         report + submission deck outline
```
