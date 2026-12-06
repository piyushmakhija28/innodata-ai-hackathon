# Requirements Traceability Matrix

Every requirement from the competition brief, mapped to where it is
satisfied in this repository.

| # | Requirement (from brief) | Where satisfied | Evidence |
|---|--------------------------|-----------------|----------|
| R1 | Clone one of the 3 designated repos at a verified baseline commit | `repos/click` @ `934813e4d421071a1b3db3973c02fe2721359a6e` (click 8.1.8, tag-verified) | local run: 331 passed (+1 platform-specific failure deselected on Windows only; passes in Linux containers) |
| R2 | Automated task-generation pipeline using Harbor v0.25.x | `pipeline/generate_tasks.py` + `pipeline/specs/` | packages executed by **official harbor CLI v0.25.0** — 10/10 trials pass (`docs/evidence/harbor-trials.json`) |
| R3 | Every task package conforms to Harbor's standardized architecture | each `tasks/<id>/` has `task.toml`, `instruction.md`, `environment/`, `solution/`, `tests/` | harbor CLI v0.25.0 parsed and ran all 5 packages; **5/5 task.toml SCHEMA-VALID against official Harbor v0.25.0 JSON Schema** |
| R4 | Containerized tasks | `environment/Dockerfile` + bundled baseline snapshot | docker build + trials |
| R5 | Clear, achievable requirements | `tasks/<id>/instruction.md` (exact behavioural spec, no test leakage) | review |
| R6 | Reference implementation | `tasks/<id>/solution/solve.sh` (synthesized patch) | solved trials reward=1 |
| R7 | Tests verify new feature while protecting existing functionality | `tests/test_outputs.py` + repo regression subset in `tests/test.sh` | unsolved reward=0, solved reward=1, regression green |
| R8 | Packages identify starting repository version | instruction.md + task.toml tags + manifest.json | per-package |
| R9 | Validation evidence: implementations satisfy requirements | `tasks/validation-results.json` (solved phase) | 5/5 PASS |
| R10 | Validation evidence: feature tests detect missing/incorrect behaviour | `tasks/validation-results.json` (unsolved phase) | 5/5 reward=0 |
| R11 | Validation evidence: regression checks protect existing functionality | regression subset runs inside verifier in both phases | pytest logs `/logs/verifier/pytest-output.log` |
| R12 | Reusable strategy (not one-off tasks) | spec format + shared generator/validator; new task = 3 files | `pipeline/specs/` |
| R13 | Visual: choose image family + problem with practical impact | chart reading for analyst agents (dashboards) | `docs/REPORT.md` §2.1 |
| R14 | Visual: explain application, why errors matter, how examples represent challenges | `docs/REPORT.md` §2.1–2.2 | — |
| R15 | Visual: automated pipeline for synthetic images + questions + verifiable answers | `pipeline/visual/generate_dataset.py` | 60 tasks / 249 questions generated |
| R16 | Visual: each task requires visual understanding + sufficient evidence | answerability engineered (separated values, ≥5% trends, sane thresholds) | `datasets/chart-understanding/manifest.json` |
| R17 | Visual: reliable method for checking answers | scoring contract (numeric ±2/±5%, exact choice/integer) + `verify.py` | 0 problems on 249 answers |
| R18 | Visual: reference answers established/validated independently of the evaluated model | answers derived from rendering data table, pre-model; recomputed by verify.py | `datasets/chart-understanding/data/*.csv` |
| R19 | Visual: use generated tasks to evaluate frontier multimodal models; investigate strengths/weaknesses | `pipeline/visual/eval_model.py` — **executed on TWO models, full dataset each, plus a fairness audit** | gemini-3.1-flash-lite **98.0%**, gemini-3.5-flash-lite **96.4%** (249/249 each, 0 errors, floor 16.3%); adversarial item-margin audit found 10 ambiguous count_above items → fixed + re-measured (78→94%, 81→91%); robust finding: trend-direction flips on small changes (both models); extension pack both 95.8%; records in `datasets/chart-understanding/results/`; analysis in REPORT §2.6 |
| R20 | Submission deck | `docs/DECK-OUTLINE.md` (10 slides, speaker notes) — to be pasted into the supplied Google Slides template | — |
| R21 | Detailed report | `docs/REPORT.md` | — |
