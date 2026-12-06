# Detailed Report — Innodata AI Hackathon Submission

## 1. Challenge 1: Automated task generation for AI coding systems

### 1.1 Problem and approach

The goal is one **reusable strategy** that turns a working repository into a
stream of realistic feature-development tasks suitable for evaluating AI
coding systems. Hand-writing tasks does not scale and invites leakage; our
pipeline makes task creation mechanical, validated and reproducible.

**Strategy — spec-driven patch synthesis.** A feature spec is a small,
declarative program: metadata + an `instruction.md` (the requirements an
agent receives) + feature tests + anchor-based edit operations that, applied
to the pinned baseline, *are* the reference implementation. The generator
turns each spec into a self-contained Harbor task package and, crucially,
**validates it before emission**.

### 1.2 Why anchor-based edits + `git archive`

- `git archive` snapshots are byte-exact and line-ending-canonical (LF), so
  the reference patch applies identically on any machine — no CRLF drift.
- Anchors are asserted unique during generation (count == 1); a spec whose
  anchor drifts fails loudly instead of silently producing a broken task.
- The patch is synthesized by difflib against the pristine snapshot, so it
  is exactly the difference the environment will see.

### 1.3 Task package conformance (Harbor v0.25.x)

Every emitted package follows the Harbor task interface:
`task.toml` (schema version, metadata, verifier/agent/environment timeouts,
resources), `instruction.md`, `environment/Dockerfile` (+ bundled baseline
snapshot so builds need no external network), `solution/solve.sh`, and
`tests/test.sh` which writes the reward to `/logs/verifier/reward.txt`.

Each package identifies its starting repository version in three places:
`instruction.md` (repo + version + commit), `task.toml` metadata tags, and
`manifest.json`.

### 1.4 Validation evidence

**Official Harbor CLI v0.25.0 end-to-end (primary evidence).** All five task
packages were executed by the actual Harbor framework (docker executor):

| Task | `nop` agent (unsolved) | `oracle` agent (solved) |
|------|------------------------|-------------------------|
| click-format-size | reward 0 | reward 1 |
| click-truncate | reward 0 | reward 1 |
| click-bytesize-type | reward 0 | reward 1 |
| click-timespan-type | reward 0 | reward 1 |
| click-hidden-arguments | reward 0 | reward 1 |

Raw evidence: `docs/evidence/harbor-trials.json` + sample verifier logs.
Every `task.toml` also validates against the official Harbor v0.25.0 JSON
Schema (`harbor task schema`, schema_version 1.4) — 5/5 SCHEMA-VALID.

Two-sided validation, run twice (locally by the generator, in Docker by the
harness).

**Achievability check (independent implementation).** To prove the
requirements are genuinely achievable and the feature tests are not
overfitted to the reference patch, fresh implementations were written from
the instruction text alone with deliberately different code structure and
run against the same feature tests: `format_size` **22/22 passed**,
`truncate` **14/14 passed**
(`docs/evidence/independent-implementation-check.txt`).

**Full-suite regression proof.** Beyond the curated regression subset, the
*entire* upstream click test suite was executed in a container with the
reference implementation applied: **628 passed, 0 failures**
(588 + 21 skipped + 1 xfailed, plus 40 shell-completion tests) — the new
features break nothing anywhere in the repository
(`docs/evidence/full-suite-regression.txt`).

1. **Reference implementation satisfies requirements** — feature tests +
   regression subset pass in a container after `solve.sh`.
2. **Feature tests detect missing/incorrect behaviour** — pristine baseline
   fails them (reward 0).
3. **Regression checks protect existing functionality** — the verifier also
   runs a curated subset of the repository's own suite (e.g.
   `tests/test_utils.py`, `tests/test_types.py`, `tests/test_arguments.py`),
   so an implementation that breaks existing behaviour scores 0.

Result: `tasks/validation-results.json` — 5/5 tasks PASS both phases.

### 1.5 Reusability

The strategy is repository-agnostic: adding a new task for any repo = one
spec directory (`spec.py` + `instruction.md` + `test_outputs.py`). The
generator, validator and Harbor emitter are shared. Scaling to 50 tasks is
authoring work, not engineering work.

### 1.6 Engineering findings captured by the pipeline

- click 8.1.8 is incompatible with pytest ≥ 9 (`pytest_generate_tests`
  hook API) → pytest pinned to 8.3.4 in all environments.
- `test_filename_formatting` is platform-sensitive (locale/encoding) —
  deselected only on Windows validation, still enforced in Linux containers.

---

## 2. Challenge 2: Visual-understanding benchmark

### 2.1 Application and why errors matter

We target **chart understanding for AI assistants and analyst agents** —
reading business dashboards. This is one of the highest-volume real uses of
multimodal models: BI reports, monitoring panels, financial summaries.
Errors matter concretely: reading `1.5GB` as `1.5MB`, calling the wrong
series the maximum, or inverting a trend leads to wrong business decisions,
wrong alerts, wrong automated actions. Unlike fuzzy creative judgement,
chart reading has hard ground truth — ideal for reliable evaluation.

### 2.2 Image family and how it represents the challenge

60 charts (bar, grouped-bar, line) rendered by matplotlib from seeded data
tables, with realistic titles, legends, axis labels, gridlines and value
ranges — the same rendering path as BI dashboards. Generation enforces
**answerability**: values within a category are well-separated (max/min is
unambiguous), trend questions are constructed with ≥5% real change, and
count-above thresholds are placed so the count is neither 0 nor "all".

### 2.3 Question types (with verifiers) — and the visual challenges they represent

Each question type isolates one visual challenge that real dashboard-reading
agents face:

| Type | Capability | Visual challenge it represents | Check |
|------|-----------|-------------------------------|-------|
| `read_value` | exact value reading | precision against axis/gridlines (small bars vs large scale) | numeric, ±2% relative |
| `max_series` | multi-series comparison | winner selection when bars are visually close | exact series name |
| `compare_trend` | trend judgement | direction on noisy, small-magnitude changes | exact choice (increase/decrease) |
| `average` | aggregation | mental summation across many rendered marks | numeric, ±5% |
| `count_above` | threshold counting | systematic enumeration (weakest real skill) | exact integer |

249 questions total across 60 tasks.

### 2.4 Reference answers are model-independent

Ground truth is computed from the data table used to render each image,
*before* any model is involved. `verify.py` re-derives every answer from the
stored CSV tables and cross-checks the published answers: **0 problems**.
No evaluated model can contaminate the references, and the data tables
double as an audit trail.

### 2.5 Evaluation harness and readout

`pipeline/visual/eval_model.py` runs any OpenAI-compatible vision model
(image + question per task), scores with the contract above, and writes
accuracy overall and **per question type** — the strengths/weaknesses
breakdown the competition asks for (e.g., exact value reading vs trend
judgement vs aggregation). Scoring logic itself is unit-sanity-checked
offline (all 8 cases pass) so harness bugs can't masquerade as model
failures.

### 2.6 Evaluation results — two frontier models, with a fairness audit

Two Gemini flash-generation models were evaluated on the **full dataset**
(249/249 questions each, 0 API errors, temperature 0, OpenAI-compatible
endpoint, free tier). During adversarial self-review we then found — and
fixed — an ambiguity flaw in ten `count_above` items, and re-measured them.

**Final scores (post fairness-fix):**

| Question type | n | gemini-3.5-flash-lite | gemini-3.1-flash-lite | Chance floor |
|---------------|---|-----------------------|------------------------|--------------|
| read_value | 60 | **100%** | **100%** | ~0% |
| max_series | 47 | **100%** | **100%** | 33% |
| average | 60 | 95% | **100%** | ~0% |
| compare_trend | 50 | 92% | **96%** | 50% |
| count_above | 32 | **94%** | **91%** | ~0% |
| **Overall** | **249** | **96.4%** | **98.0%** | **16.3%** |

Raw per-question records:
`datasets/chart-understanding/results/gemini-3.5-flash-lite.json` and
`.../gemini-3.1-flash-lite.json` (pre-fix snapshots retained as
`*-v1-ambiguous-backup.json` for full auditability).

**The fairness audit (benchmarking lesson).** Our first pass scored
`count_above` at 78% / 81% and called counting the weakest capability.
Before publishing that claim we audited every item's margin: **10 of 32
count_above questions had a series value within 2% of the printed
threshold** — visually ambiguous for any reader. We regenerated all
thresholds with a guaranteed >=5% separation from every value
(`pipeline/visual/fix_count_above.py`, deterministic, images and data
untouched) and re-measured both models on the corrected items. The counting
gap collapsed from 78%→94% and 81%→91%: **most of the apparent model
weakness was actually benchmark ambiguity.** This is exactly why item-level
margin auditing must precede any model-weakness claim — a lesson the
submission demonstrates operationally, not just preaches.

**What remains after the fix (13 failures across both models):**
1. **Trend direction flips on small changes** — the most robust real finding:
   6 of 50 `compare_trend` wrong across both models, all clean
   increase/decrease inversions on small-magnitude line changes; present in
   both generations.
2. **Residual counting errors on well-separated items** — 3 of 32 for the
   newer model (clean off-by-one: 4→3), showing enumeration is still the
   relatively weakest skill even after removing ambiguity.
3. **Format compliance under strict scoring** — 3 failures in the older
   model were verbose reasoning strings where the final number was buried in
   prose (the newer model: zero) — a deployment-real failure mode for agents
   that must emit machine-readable answers.

**Spot-check on the larger tier (supplementary).** Free-tier daily quotas
limit the larger flash class to ~20 requests/day, so **gemini-3.5-flash** was
run on a matched 20-question subset (4 tasks x 5 questions): **20/20 (100%)**
— and both lite models score 20/20 and 19/20 on the same subset. Honest
reading: on a 20-question sample all three models are at ceiling; the
full-dataset differences above are where the signal lives. The spot-check
confirms the harness and scoring transfer across model tiers without
modification.

### 2.7 Security & hygiene review (focused)

Reviewed from a trust-boundary perspective (source-first, evidence-backed):

- **Secrets**: the API key lives only in a git-excluded local file
  (`.secrets/`), is read at runtime by `eval_model.py`, and is sent solely in
  the `Authorization` header. A repository-wide pattern scan of all logs,
  datasets, task packages, docs and artifacts found **zero key occurrences**.
- **Execution boundaries**: task containers are isolated docker sandboxes by
  design (Harbor executor); the verifier writes only `/logs/verifier/*`.
  Environment images contain no secrets (only the baseline repo snapshot).
- **Input handling**: the pipeline imports only repository-local spec modules
  (trusted inputs), asserts anchor uniqueness before patching, and validates
  every generated package against the official Harbor JSON Schema before
  submission.
- **Determinism/reproducibility**: seeded generation (`--seed`), pinned
  baseline commit, pinned pytest, LF-normalized snapshots — byte-identical
  regeneration verified.

No vulnerabilities with a real trust boundary were found; the review is
recorded here rather than as a formal audit artifact given the prototype's
scope (local CLI tooling, no network service, no multi-tenant data).

### 2.8 Known limitations (honest scope)

- Chart styles in the main dataset are a controlled subset (2 renderers);
  real dashboards add log scales, dual axes, small multiples — the extension
  pack (pie + stacked) demonstrates the renderer extension path.
- Numeric tolerance (±2/±5%) absorbs pixel-reading noise but would reject
  systematically misread units — by design.
- Both evaluated models are Gemini flash-generation (free-tier daily quota
  limits the larger flash class to ~20 requests/day; a spot-check head-to-head
  on the stronger tier is included as supplementary evidence). The harness
  accepts any OpenAI-compatible vision endpoint, so the benchmark re-runs on
  any frontier model unchanged.
- **Extension pack evaluated**: both models also ran the pie/stacked
  extension (24 questions each, 0 API errors) — both scored **95.8%**;
  `share_value` (angle-based proportion estimation, no numeric labels) was
  the only failing type for both (1/6 each), confirming proportion estimation
  is a real capability gap while stacked-bar decomposition is near-solved.
  Records: `datasets/chart-understanding/extension/results/`.
- An **extension pack** (`datasets/chart-understanding/extension/`, 12 tasks
  / 24 questions, verified 0 problems) adds pie charts (proportion/angle
  estimation) and stacked bars (part-whole decomposition) — demonstrating the
  pipeline extends to new image families without touching the evaluated main
  dataset.
