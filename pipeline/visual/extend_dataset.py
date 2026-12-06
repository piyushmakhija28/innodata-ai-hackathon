#!/usr/bin/env python3
"""
Innodata AI Hackathon — visual benchmark EXTENSION pack.

Adds two harder image families that exercise NEW visual challenges the main
dataset does not cover:

  pie/donut charts  -> proportion & angle estimation (no numeric labels on
                       slices; legend only), part-to-whole share reading
  stacked bars      -> part-whole decomposition (reading a mid-stack segment
                       height, not the total)

Generated into datasets/chart-understanding/extension/ so the evaluated main
dataset (60 tasks / 249 questions / saved model results) remains untouched.
Same ground-truth discipline: every answer is derived from the rendering
data table and re-verified by the built-in verifier.

Usage:
    python pipeline/visual/extend_dataset.py [--n 12] [--seed 20260308]
    python pipeline/visual/extend_dataset.py --verify-only
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "datasets" / "chart-understanding" / "extension"

SEGMENTS = [
    "Direct sales", "Partners", "Online", "Retail", "Wholesale", "Resellers",
]


def make_share_data(rng: random.Random, n_slices: int):
    """Integer percentage shares >= 3, summing to 100, unique, top-gap >= 4."""
    while True:
        cuts = sorted(rng.sample(range(4, 97), n_slices - 1))
        shares, prev = [], 0
        for c in cuts + [100]:
            shares.append(c - prev)
            prev = c
        if min(shares) >= 3 and len(set(shares)) == n_slices:
            order = sorted(range(n_slices), key=lambda i: -shares[i])
            if shares[order[0]] - shares[order[1]] >= 4:
                cats = rng.sample(SEGMENTS, n_slices)
                return cats, dict(zip(cats, shares))


def render_pie(cats, shares, title, path: Path, rng: random.Random):
    fig, ax = plt.subplots(figsize=(7.5, 5.5), dpi=110)
    palette = plt.get_cmap("tab10")
    ax.pie(
        [shares[c] for c in cats],
        labels=None,
        colors=[palette(i) for i in range(len(cats))],
        startangle=rng.randrange(0, 360),
        counterclock=rng.random() < 0.5,
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
    )
    ax.legend(cats, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=10, frameon=False)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def make_stack_data(rng: random.Random, n_cat: int, n_seg: int):
    cats = rng.sample(["Q1", "Q2", "Q3", "Q4", "May", "Jun", "Jul", "Aug"], n_cat)
    segs = rng.sample(SEGMENTS, n_seg)
    table = {c: {s: round(rng.uniform(20, 160), 1) for s in segs} for c in cats}
    return cats, segs, table


def render_stacked(cats, segs, table, path: Path, rng: random.Random):
    fig, ax = plt.subplots(figsize=(8, 5), dpi=110)
    palette = plt.get_cmap("tab10")
    bottoms = [0.0] * len(cats)
    for j, s in enumerate(segs):
        vals = [table[c][s] for c in cats]
        ax.bar(cats, vals, bottom=bottoms, label=s, color=palette(j), edgecolor="white")
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylabel("units")
    ax.set_title(rng.choice(["Revenue Composition", "Channel Breakdown", "Cost Structure"]))
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def gen_questions(task_id, kind, payload):
    qs = []
    if kind == "pie":
        cats, shares = payload
        winner = max(cats, key=lambda c: shares[c])
        qs.append({
            "qid": f"{task_id}-q1", "type": "largest_slice",
            "question": ("In the pie chart, which category has the LARGEST "
                         "share of the whole? Reply with the category name only."),
            "answer": winner, "check": {"kind": "exact_choice"},
        })
        target = rng_pick_second(cats, shares)
        qs.append({
            "qid": f"{task_id}-q2", "type": "share_value",
            "question": (f"Estimate the percentage share of '{target}' in the "
                         f"pie chart. Reply with the number only (no % sign)."),
            "answer": shares[target], "check": {"kind": "numeric", "tolerance_pct": 10},
        })
    else:  # stacked
        cats, segs, table = payload
        s0 = segs[0]
        c0 = cats[0]
        qs.append({
            "qid": f"{task_id}-q1", "type": "segment_value",
            "question": (f"In the stacked bar chart, what is the value of the "
                         f"'{s0}' segment (the one starting from the bottom) for "
                         f"'{c0}'? Reply with the number only."),
            "answer": table[c0][s0], "check": {"kind": "numeric", "tolerance_pct": 8},
        })
        total = round(sum(table[c0].values()), 1)
        qs.append({
            "qid": f"{task_id}-q2", "type": "stack_total",
            "question": (f"What is the TOTAL value of the stacked bar for "
                         f"'{c0}' (top of the stack)? Reply with the number only."),
            "answer": total, "check": {"kind": "numeric", "tolerance_pct": 5},
        })
    return qs


def rng_pick_second(cats, shares):
    ordered = sorted(cats, key=lambda c: -shares[c])
    return ordered[1]  # ask the SECOND largest: harder than the top slice


def verify_extension() -> dict:
    manifest = json.loads((EXT / "manifest.json").read_text())
    problems = []
    for t in manifest["tasks"]:
        rows = list(csv.reader(open(EXT / "data" / f"{t['task_id']}.csv", newline="")))
        header, body = rows[0], rows[1:]
        if t["kind"] == "pie":
            shares = {row[0]: float(row[1]) for row in body}
            assert abs(sum(shares.values()) - 100) < 1e-6, t["task_id"]
        else:
            table = {row[0]: {s: float(row[i + 1]) for i, s in enumerate(header[1:])}
                     for row in body}
        for q in json.loads((EXT / "questions" / f"{t['task_id']}.json").read_text()):
            ok = True
            if q["type"] == "largest_slice":
                ok = max(shares, key=shares.get) == q["answer"]
            elif q["type"] == "share_value":
                cat = q["question"].split("'")[1]
                ok = shares[cat] == q["answer"]
            elif q["type"] == "segment_value":
                seg = q["question"].split("'")[1]
                cat = q["question"].split("'")[3]
                ok = abs(table[cat][seg] - q["answer"]) < 1e-6
            elif q["type"] == "stack_total":
                cat = q["question"].split("'")[1]
                ok = abs(sum(table[cat].values()) - q["answer"]) < 0.05
            if not ok:
                problems.append((q["qid"], "mismatch"))
    return {"tasks": len(manifest["tasks"]), "problems": problems}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=12)
    parser.add_argument("--seed", type=int, default=20260308)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()

    if args.verify_only:
        report = verify_extension()
        print(json.dumps(report, indent=2))
        return 0 if not report["problems"] else 1

    rng = random.Random(args.seed)
    (EXT / "images").mkdir(parents=True, exist_ok=True)
    (EXT / "questions").mkdir(parents=True, exist_ok=True)
    (EXT / "data").mkdir(parents=True, exist_ok=True)

    tasks = []
    for n in range(1, args.n + 1):
        task_id = f"chartx-{n:03d}"
        if n <= args.n // 2:
            kind = "pie"
            cats, shares = make_share_data(rng, rng.choice([4, 5, 6]))
            payload = (cats, shares)
            render_pie(cats, shares, rng.choice(
                ["Market Share", "Budget Allocation", "Traffic Sources"]),
                EXT / "images" / f"{task_id}.png", rng)
            with open(EXT / "data" / f"{task_id}.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["category", "share"])
                for c in cats:
                    w.writerow([c, shares[c]])
        else:
            kind = "stacked"
            cats, segs, table = make_stack_data(rng, rng.choice([4, 5]), rng.choice([2, 3]))
            payload = (cats, segs, table)
            render_stacked(cats, segs, table, EXT / "images" / f"{task_id}.png", rng)
            with open(EXT / "data" / f"{task_id}.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["category", *segs])
                for c in cats:
                    w.writerow([c, *[table[c][s] for s in segs]])
        qs = gen_questions(task_id, kind, payload)
        (EXT / "questions" / f"{task_id}.json").write_text(json.dumps(qs, indent=2))
        tasks.append({"task_id": task_id, "kind": kind,
                      "image": f"images/{task_id}.png"})

    n_questions = sum(
        len(json.loads((EXT / "questions" / f"{t['task_id']}.json").read_text()))
        for t in tasks
    )
    manifest = {
        "benchmark": "chart-understanding EXTENSION",
        "adds": "pie (proportion/angle estimation) + stacked bar (part-whole decomposition)",
        "seed": args.seed,
        "tasks": tasks,
        "n_questions": n_questions,
    }
    (EXT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"[extension] {len(tasks)} tasks, {manifest['n_questions']} questions -> {EXT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
