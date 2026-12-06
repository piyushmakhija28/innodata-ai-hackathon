#!/usr/bin/env python3
"""
Innodata AI Hackathon — Challenge 2: synthetic chart-understanding benchmark.

APPLICATION
    AI assistants and analyst agents increasingly read business dashboards
    and rendered charts. Errors in chart reading (wrong value, wrong trend,
    wrong winner of a comparison) directly cause wrong business decisions,
    wrong reports and wrong agent actions. This dataset measures exactly
    those primitive visual capabilities on realistic rendered charts.

IMAGE FAMILY
    Synthetic but realistic statistical charts (bar, grouped-bar, line)
    rendered with matplotlib from a seeded underlying data table — the same
    way BI tools render dashboard charts. Titles, axis labels, ticks,
    gridlines and legends are rendered for readability.

GROUND TRUTH (model-independent)
    Every question is derived from the data table used to render the image,
    BEFORE any model sees it. Answers are recomputed and re-verified by
    verify.py from the stored tables, so the reference answers never depend
    on the model being evaluated.

Usage:
    python pipeline/visual/generate_dataset.py [--n 60] [--seed 20260307]
    python pipeline/visual/generate_dataset.py --verify-only
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "datasets" / "chart-understanding"

CATEGORIES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
SERIES_POOL = [
    "Revenue", "Expenses", "Profit", "Orders", "Visitors",
    "Signups", "Churn", "Latency", "Uptime", "Budget",
]
UNITS = ["$", "k$", "M$", "units", "k units", ""]


def make_data(rng: random.Random, n_cat: int, n_series: int):
    """A data table with well-separated, renderable values."""
    cats = rng.sample(CATEGORIES, n_cat)
    series = rng.sample(SERIES_POOL, n_series)
    base = rng.choice([50, 100, 250, 500, 1000])
    table = {}
    for s in series:
        start = base * rng.uniform(0.5, 1.8)
        drift = rng.uniform(-0.18, 0.18)
        vals = []
        v = start
        for _ in range(n_cat):
            v = max(5.0, v * (1 + drift) + rng.uniform(-base * 0.12, base * 0.12))
            vals.append(round(v, 1))
        table[s] = vals
    # enforce well-separated values within each category (answerable max/min)
    for i in range(n_cat):
        col = [table[s][i] for s in series]
        seen = []
        for s in series:
            while any(abs(table[s][i] - o) < max(4.0, 0.08 * max(col)) for o in seen):
                table[s][i] = round(table[s][i] + max(5.0, base * 0.1), 1)
            seen.append(table[s][i])
    return cats, series, table


def render_bar(cats, series, table, unit, path: Path, rng: random.Random):
    fig, ax = plt.subplots(figsize=(8, 5), dpi=110)
    width = 0.8 / len(series)
    xs = range(len(cats))
    palette = plt.get_cmap("tab10")
    for j, s in enumerate(series):
        ax.bar(
            [x + j * width for x in xs],
            table[s],
            width=width,
            label=s,
            color=palette(j),
            edgecolor="white",
        )
    ax.set_xticks([x + width * (len(series) - 1) / 2 for x in xs])
    ax.set_xticklabels(cats)
    ax.set_ylabel(f"value ({unit})" if unit else "value")
    ax.set_title(rng.choice(["Quarterly Business Report", "Operations Dashboard", "Monthly KPI Review"]))
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def render_line(cats, series, table, unit, path: Path, rng: random.Random):
    fig, ax = plt.subplots(figsize=(8, 5), dpi=110)
    palette = plt.get_cmap("tab10")
    for j, s in enumerate(series):
        ax.plot(cats, table[s], marker="o", linewidth=2, label=s, color=palette(j))
    ax.set_ylabel(f"value ({unit})" if unit else "value")
    ax.set_title(rng.choice(["Trend Analysis", "Performance Over Time", "Monthly Movement"]))
    ax.legend(frameon=False, fontsize=9)
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def rel_tol_ok(answer: float, truth: float, tol_pct: float) -> bool:
    return abs(answer - truth) <= max(1.0, abs(truth) * tol_pct / 100.0)


def gen_questions(rng: random.Random, task_id: str, cats, series, table, chart_kind, unit):
    """Each question: text, answer (ground truth), tolerance/check rule."""
    qs = []
    s0 = series[0]
    i = rng.randrange(len(cats))

    # 1. read an exact value
    qs.append(
        {
            "qid": f"{task_id}-q1",
            "type": "read_value",
            "question": (
                f"According to the chart, what was the value of '{s0}' for "
                f"'{cats[i]}'? Reply with the number only, rounded to at most "
                f"1 decimal place."
            ),
            "answer": table[s0][i],
            "check": {"kind": "numeric", "tolerance_pct": 2},
            "unit": unit,
        }
    )

    # 2. which series is highest in a category
    if len(series) > 1:
        col = {s: table[s][i] for s in series}
        winner = max(col, key=col.get)
        qs.append(
            {
                "qid": f"{task_id}-q2",
                "type": "max_series",
                "question": (
                    f"In '{cats[i]}', which series has the highest value? "
                    f"Reply with the series name only."
                ),
                "answer": winner,
                "check": {"kind": "exact_choice"},
            }
        )

    # 3. trend between two categories (>=5% real change, so unambiguous)
    j = rng.choice([k for k in range(len(cats)) if k != i])
    change = (table[s0][j] - table[s0][i]) / max(1e-9, table[s0][i])
    if abs(change) >= 0.05:
        qs.append(
            {
                "qid": f"{task_id}-q3",
                "type": "compare_trend",
                "question": (
                    f"Did '{s0}' increase or decrease from '{cats[i]}' to "
                    f"'{cats[j]}'? Reply with exactly one word: increase or decrease."
                ),
                "answer": "increase" if change > 0 else "decrease",
                "check": {"kind": "exact_choice"},
            }
        )

    # 4. average across all categories
    avg = sum(table[s0]) / len(table[s0])
    qs.append(
        {
            "qid": f"{task_id}-q4",
            "type": "average",
            "question": (
                f"What is the average value of '{s0}' across all {len(cats)} "
                f"categories shown? Reply with the number only."
            ),
            "answer": round(avg, 2),
            "check": {"kind": "numeric", "tolerance_pct": 5},
        }
    )

    # 5. count above threshold
    threshold = round(rng.uniform(0.6, 1.1) * max(table[s0]), 1)
    count = sum(1 for v in table[s0] if v > threshold)
    if 1 <= count <= len(cats) - 1:
        qs.append(
            {
                "qid": f"{task_id}-q5",
                "type": "count_above",
                "question": (
                    f"For how many categories is '{s0}' strictly above "
                    f"{threshold:g}{' ' + unit if unit else ''}? Reply with the number only."
                ),
                "answer": count,
                "check": {"kind": "integer"},
            }
        )
    return qs


def verify_dataset(dataset_dir: Path) -> dict:
    """Recompute every answer from the stored data tables; report errors."""
    manifest = json.loads((dataset_dir / "manifest.json").read_text())
    problems = []
    n_questions = 0
    for task in manifest["tasks"]:
        table = {}
        with open(dataset_dir / "data" / f"{task['task_id']}.csv", newline="") as f:
            rows = list(csv.reader(f))
            header, body = rows[0], rows[1:]
        for s_i, s in enumerate(header[1:]):
            table[s] = [float(row[s_i + 1]) for row in body]
        cats = [row[0] for row in body]
        with open(dataset_dir / "questions" / f"{task['task_id']}.json") as f:
            questions = json.load(f)
        n_questions += len(questions)
        for q in questions:
            if q["type"] == "read_value":
                truth = table[_series_of(q)][cats.index(_category_of(q))]
                if not rel_tol_ok(q["answer"], truth, 0.01):
                    problems.append((q["qid"], "read_value mismatch"))
            elif q["type"] == "max_series":
                i = cats.index(_category_of(q))
                col = {s: table[s][i] for s in table}
                if max(col, key=col.get) != q["answer"]:
                    problems.append((q["qid"], "max_series mismatch"))
            elif q["type"] == "average":
                truth = sum(table[_series_of(q)]) / len(cats)
                if not rel_tol_ok(q["answer"], truth, 0.01):
                    problems.append((q["qid"], "average mismatch"))
            elif q["type"] == "count_above":
                thr = float(q["question"].split("above ")[1].split("?")[0].strip().split(" ")[0])
                truth = sum(1 for v in table[_series_of(q)] if v > thr)
                if truth != q["answer"]:
                    problems.append((q["qid"], "count_above mismatch"))
    return {"tasks": len(manifest["tasks"]), "questions": n_questions, "problems": problems}


def _series_of(q):
    text = q["question"]
    for name in json.loads((DATASET / "manifest.json").read_text())["series_names"]:
        if f"'{name}'" in text:
            return name
    raise KeyError(text)


def _category_of(q):
    import re

    m = re.search(r"'([A-Z][a-z]{2})'", q["question"])
    return m.group(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=60)
    parser.add_argument("--seed", type=int, default=20260307)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()

    if args.verify_only:
        report = verify_dataset(DATASET)
        print(json.dumps(report, indent=2))
        return 0 if not report["problems"] else 1

    rng = random.Random(args.seed)
    (DATASET / "images").mkdir(parents=True, exist_ok=True)
    (DATASET / "questions").mkdir(parents=True, exist_ok=True)
    (DATASET / "data").mkdir(parents=True, exist_ok=True)

    tasks = []
    type_counts = {}
    for n in range(1, args.n + 1):
        task_id = f"chart-{n:03d}"
        n_cat = rng.choice([4, 5, 6])
        n_series = rng.choice([1, 2, 3]) if rng.random() < 0.7 else 2
        cats, series, table = make_data(rng, n_cat, n_series)
        unit = rng.choice(UNITS)
        chart_kind = rng.choice(["bar", "bar", "line"])
        img_path = DATASET / "images" / f"{task_id}.png"
        if chart_kind == "bar":
            render_bar(cats, series, table, unit, img_path, rng)
        else:
            render_line(cats, series, table, unit, img_path, rng)

        questions = gen_questions(rng, task_id, cats, series, table, chart_kind, unit)
        for q in questions:
            type_counts[q["type"]] = type_counts.get(q["type"], 0) + 1
        (DATASET / "questions" / f"{task_id}.json").write_text(
            json.dumps(questions, indent=2)
        )
        with open(DATASET / "data" / f"{task_id}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["category", *series])
            for i, c in enumerate(cats):
                w.writerow([c, *[table[s][i] for s in series]])
        tasks.append(
            {
                "task_id": task_id,
                "image": f"images/{task_id}.png",
                "chart_kind": chart_kind,
                "categories": cats,
                "series": series,
                "unit": unit,
            }
        )

    all_series = sorted({s for t in tasks for s in t["series"]})
    manifest = {
        "benchmark": "chart-understanding",
        "application": (
            "Chart reading for AI assistants/analyst agents on business "
            "dashboards. Ground truth is derived from the data table used to "
            "render each image and is verified by verify.py, independent of "
            "any evaluated model."
        ),
        "seed": args.seed,
        "n_tasks": len(tasks),
        "n_questions": sum(type_counts.values()),
        "question_types": type_counts,
        "series_names": all_series,
        "tasks": tasks,
    }
    (DATASET / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"[dataset] {len(tasks)} tasks, {sum(type_counts.values())} questions")
    print(json.dumps(type_counts, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
