# Submission Deck Outline

Template: (the supplied Google Slides template). One slide per section below;
speaker notes = the bullet text.

---

## Slide 1 — Title
- Team name, track: **Automated Evaluation Task Generation**
- One-liner: *"Two validated pipelines: Harbor feature-dev task generation on
  pallets/click@8.1.8, and a 249-question chart-understanding benchmark with
  model-independent ground truth."*

## Slide 2 — Problem
- AI evaluations are only as good as their tasks; hand-made tasks don't
  scale, leak, or validate.
- Coding agents need *realistic feature work*: requirements + reference
  implementation + tests that protect existing behaviour.
- Multimodal agents need *visually verifiable* capabilities (chart reading
  drives real business decisions).

## Slide 3 — Solution overview (architecture)
- Challenge 1 diagram: `spec.py (edits) → git archive snapshot → apply edits
  → synthesized patch → two-sided validation → Harbor task package`.
- Challenge 2 diagram: `seeded data table → rendered chart → questions from
  the table (pre-model) → verify.py recomputation → eval harness`.

## Slide 4 — Challenge 1: strategy
- Spec-driven patch synthesis; anchor-based edits asserted unique.
- Two-sided validation BEFORE emission: reference passes, baseline fails.
- Regression subsets protect existing functionality inside the verifier.

## Slide 5 — Challenge 1: proof it works
- 5 task packages emitted on click 8.1.8 @ 934813e4
  (format_size, truncate, ByteSize, TimeSpan, hidden arguments).
- Docker trials: unsolved → reward 0; solved → reward 1 — **5/5 PASS**
  (tasks/validation-results.json).
- Reproducibility findings: pytest pinned 8.3.4; LF-normalized snapshots.

## Slide 6 — Challenge 2: benchmark design
- Application: chart reading for analyst agents/assistants.
- 60 charts / 249 questions; 5 capability axes (read, compare, trend,
  aggregate, count).
- Answerability engineered: separated values, ≥5% trends, sane thresholds.

## Slide 7 — Challenge 2: trustworthy ground truth
- Answers derived from the rendering data table, before any model sees it.
- verify.py recomputes all 249 answers → 0 problems.
- Numeric tolerances (±2/±5%) + exact-match categories.

## Slide 8 — Evaluation results (executed, two models + fairness audit)
- Full dataset, both models: 249/249 questions, 0 API errors.
- **gemini-3.1-flash-lite: 98.0%** · **gemini-3.5-flash-lite: 96.4%**
  (chance floor 16.3%).
- **The fairness audit (our differentiator):** first pass said counting was
  the weakest skill (78%/81%); margin auditing found 10 ambiguous items;
  after fixing thresholds (>=5% separation) the gap collapsed (94%/91%).
  Lesson: audit item margins before claiming model weakness.
- Robust real finding: trend-direction flips on small changes (both models).
- Spot-check on the larger tier (20q): 100% — harness transfers across tiers.
- Extension pack (pie/stacked, 24q): both models 95.8%; angle estimation is
  the only failing type.

## Slide 9 — Reusability & scaling
- New coding task = 1 spec directory (3 files); generator/validator shared.
- New visual capability = one renderer + question template; verifier shared.
- Both pipelines are offline-reproducible (seeded, pinned, snapshot-based).

## Slide 10 — Roadmap
- Scale specs to 50+ tasks; difficulty ladder via spec parameters.
- Add log-scale/dual-axis/small-multiple renderers; harder distractors.
- Run frontier models across both benchmarks; publish per-capability matrix.
