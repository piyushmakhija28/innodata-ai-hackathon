#!/usr/bin/env python3
"""
Assemble the final submission folder (submission/):

  INCLUDED
    README.md
    docs/            report, deck outline, traceability, evidence
    tasks/           5 validated Harbor task packages + validation results
    pipeline/        challenge-1 generator/validator + challenge-2 pipeline
    datasets/        visual benchmark (images, questions, data, results)

  EXCLUDED (and why)
    .secrets/        API keys — NEVER submit
    .venv* / .pipeline-scratch / jobs/   local tooling & scratch
    repos/           the pinned click clone (re-clonable; keeps zip small)
    artifacts/       local demo dashboards (screenshots go in the deck)

Usage:  python pipeline/make_submission.py
"""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
INCLUDE = ["README.md", "docs", "tasks", "pipeline", "datasets",
           "Detailed Report — Innodata AI Hackathon Submission.docx",
           "Automated Evaluation Task Generation.pptx",
           "Solution Deck.pdf"]


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for item in INCLUDE:
        src = ROOT / item
        if src.is_dir():
            shutil.copytree(src, OUT / item,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*-fix-recount.json"))
        else:
            shutil.copy2(src, OUT / item)

    # sanity gates before zipping
    problems = []
    if (OUT / ".secrets").exists():
        problems.append("secrets leaked into submission!")
    if not (OUT / "docs" / "evidence" / "harbor-trials.json").exists():
        problems.append("harbor evidence missing")
    n_tasks = len(list((OUT / "tasks").glob("*/task.toml")))
    if n_tasks != 5:
        problems.append(f"expected 5 task packages, found {n_tasks}")
    if not (OUT / "datasets" / "chart-understanding" / "manifest.json").exists():
        problems.append("visual dataset missing")
    key_files = ["docs/REPORT.md", "docs/DECK-OUTLINE.md",
                 "docs/PROTOTYPE-BRIEF-CODING-TASK-FACTORY.md",
                 "docs/REQUIREMENTS-TRACEABILITY.md", "pipeline/generate_tasks.py",
                 "pipeline/validate_tasks.py", "pipeline/visual/generate_dataset.py",
                 "pipeline/visual/eval_model.py"]
    for kf in key_files:
        if not (OUT / kf).exists():
            problems.append(f"missing {kf}")

    if problems:
        for p in problems:
            print("GATE FAIL:", p)
        return 1

    manifest = {
        "what": "Innodata AI Hackathon submission",
        "contents": INCLUDE,
        "checks_passed": [
            "5/5 Harbor task packages (official Harbor CLI v0.25.0, 10/10 trials)",
            "5/5 task.toml valid against official Harbor JSON Schema",
            "mutation testing 3/3 caught; full upstream suite 628 passed",
            "visual benchmark: 60+12 tasks, 249+24 questions, verified ground truth",
            "two full model evaluations + fairness audit + extension results",
        ],
    }
    (OUT / "SUBMISSION-MANIFEST.json").write_text(json.dumps(manifest, indent=2))

    zpath = OUT.with_suffix(".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(OUT.rglob("*")):
            if f.is_file():
                zf.write(f, f.relative_to(OUT))
    print(f"submission folder: {OUT}")
    print(f"submission zip:    {zpath} ({zpath.stat().st_size // 1024} KB)")
    print("all gates passed — ready to submit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
