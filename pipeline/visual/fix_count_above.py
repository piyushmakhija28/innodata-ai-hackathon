#!/usr/bin/env python3
"""
Adversarial self-review fix: de-ambiguate count_above questions.

Found during judge-perspective review: 10 of 32 count_above questions had a
series value within 2% of the printed threshold — visually ambiguous (any
reader, human or model, could reasonably miscount). This script re-picks each
threshold so that EVERY series value is at least MIN_GAP percent away from
the threshold, while keeping the count interesting (1 <= count <= n-1).
Only the question text (threshold) and its answer change; images and data
tables are untouched, so all other question types and their evaluation
results remain valid.

Usage:
    python pipeline/visual/fix_count_above.py            # apply + verify
    python pipeline/visual/fix_count_above.py --report   # audit only
"""

from __future__ import annotations

import csv
import glob
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "datasets" / "chart-understanding"
MIN_GAP_PCT = 5.0


def fix_question(q: dict, series_vals: dict[str, list[float]], rng: random.Random) -> bool:
    """Return True if the threshold was replaced with a well-separated one.

    Tries the original series first; if its values are too tightly clustered
    for any well-separated threshold to exist, falls back to other series in
    the same chart (the question is re-asked about that series).
    """
    old_thr = float(q["question"].split("above ")[1].split("?")[0].split(" ")[0])
    original_series = q["question"].split("'")[1]
    cur_gap = min(abs(v - old_thr) / old_thr for v in series_vals[original_series]) * 100
    if cur_gap >= MIN_GAP_PCT:
        return False

    unit = f" {q['unit']}" if q.get("unit") else ""
    # try original series first, then the others (deterministic order)
    candidates = [original_series] + sorted(s for s in series_vals if s != original_series)
    for series_name in candidates:
        vals = series_vals[series_name]
        lo, hi = max(0.55 * max(vals), min(vals) * 1.02), min(1.15 * max(vals), max(vals) * 0.98)
        for _ in range(600):
            cand = round(rng.uniform(lo, hi), 1)
            if cand <= 0:
                continue
            gap = min(abs(v - cand) / cand for v in vals) * 100
            count = sum(1 for v in vals if v > cand)
            if gap >= MIN_GAP_PCT and 1 <= count <= len(vals) - 1:
                q["question"] = (
                    f"For how many categories is '{series_name}' "
                    f"strictly above {cand:g}{unit}? Reply with the number only."
                )
                q["answer"] = count
                q["threshold_min_gap_pct"] = round(gap, 2)
                return True
    raise RuntimeError(f"no valid threshold for any series in {q['qid']}")


def main(report_only: bool) -> int:
    rng = random.Random(20260309)  # deterministic fix
    changed, skipped = 0, 0
    for qf in sorted(glob.glob(str(DATASET / "questions" / "*.json"))):
        path = Path(qf)
        tid = path.stem
        rows = list(csv.reader(open(DATASET / "data" / f"{tid}.csv", newline="")))
        questions = json.loads(path.read_text())
        dirty = False
        for q in questions:
            if q["type"] != "count_above":
                continue
            header = rows[0]
            series_vals = {
                s: [float(r[i + 1]) for r in rows[1:]]
                for i, s in enumerate(header[1:])
            }
            if fix_question(q, series_vals, rng):
                changed += 1
                dirty = True
            else:
                skipped += 1
        if dirty and not report_only:
            path.write_text(json.dumps(questions, indent=2))

    # full re-verification of every count_above question after the fix
    problems = []
    for qf in sorted(glob.glob(str(DATASET / "questions" / "*.json"))):
        path = Path(qf)
        tid = path.stem
        rows = list(csv.reader(open(DATASET / "data" / f"{tid}.csv", newline="")))
        for q in json.loads(path.read_text()):
            if q["type"] != "count_above":
                continue
            series_name = q["question"].split("'")[1]
            header = rows[0]
            col = header.index(series_name)
            vals = [float(r[col]) for r in rows[1:]]
            thr = float(q["question"].split("above ")[1].split("?")[0].split(" ")[0])
            gap = min(abs(v - thr) / thr for v in vals) * 100
            truth = sum(1 for v in vals if v > thr)
            if gap < MIN_GAP_PCT - 1e-9 or truth != q["answer"]:
                problems.append((q["qid"], round(gap, 2)))

    print(f"thresholds replaced: {changed}, already clean: {skipped}")
    print(f"post-fix verification: {len(problems)} problems "
          f"{'(ALL count_above items now >=5% separated and answers verified)' if not problems else problems}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main("--report" in __import__("sys").argv))
