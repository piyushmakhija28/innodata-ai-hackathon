#!/usr/bin/env python3
"""
Innodata AI Hackathon — Challenge 2: model evaluation harness.

Evaluates any OpenAI-compatible multimodal chat model against the
chart-understanding dataset:

    python pipeline/visual/eval_model.py \
        --model gpt-4o \
        --base-url https://api.openai.com/v1 \
        --api-key-env OPENAI_API_KEY \
        --limit 20

Scoring rules mirror the benchmark contract:
  - read_value / average : numeric within tolerance % (relative)
  - max_series           : exact series-name match (case-insensitive)
  - compare_trend        : exact choice (increase / decrease)
  - count_above          : exact integer

Writes datasets/chart-understanding/results/<model>.json and a printed
accuracy breakdown by question type (strengths / weaknesses evidence).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET = ROOT / "datasets" / "chart-understanding"


def load_tasks(dataset: Path, limit: int | None):
    manifest = json.loads((dataset / "manifest.json").read_text())
    tasks = manifest["tasks"]
    if limit:
        tasks = tasks[:limit]
    return tasks


def ask_model(base_url, api_key, model, question, image_path, retries=6, max_tokens=200):
    data_url = "data:image/png;base64," + base64.b64encode(
        Path(image_path).read_bytes()
    ).decode()
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": question},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0,
        }
    ).encode()
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                out = json.loads(resp.read())
            return out["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode()[:200]
            except Exception:
                pass
            if attempt == retries - 1:
                return f"__ERROR__ {exc} {body}"
            # rate limits need long backoff; other errors retry quickly
            wait = min(60, 10 * 2**attempt) if exc.code == 429 else 2 * (attempt + 1)
            time.sleep(wait)
            req = urllib.request.Request(  # body stream is consumed; rebuild
                req.full_url,
                data=req.data,
                headers=req.headers,
                method=req.get_method(),
            )
        except Exception as exc:  # noqa: BLE001
            if attempt == retries - 1:
                return f"__ERROR__ {exc}"
            time.sleep(2 * (attempt + 1))
    return "__ERROR__ retries exhausted"


def extract_number(text: str) -> float | None:
    m = re.search(r"-?\d+(?:[,.]\d+)?", text.replace(",", ""))
    return float(m.group()) if m else None


def score(question: dict, raw_answer: str) -> bool:
    if raw_answer.startswith("__ERROR__"):
        return False
    text = raw_answer.strip()
    check = question["check"]
    if check["kind"] == "numeric":
        num = extract_number(text)
        if num is None:
            return False
        tol = max(1.0, abs(question["answer"]) * check["tolerance_pct"] / 100.0)
        return abs(num - question["answer"]) <= tol
    if check["kind"] == "integer":
        num = extract_number(text)
        return num is not None and abs(num - question["answer"]) < 1e-9
    if check["kind"] == "exact_choice":
        answer = str(question["answer"]).lower()
        return answer in text.lower()
    raise ValueError(check["kind"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument(
        "--api-key-file",
        default=None,
        help="read the API key from this file instead of the env var",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--dataset",
        default=str(DEFAULT_DATASET),
        help="dataset directory (main benchmark or extension pack)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=200,
        help="max completion tokens (raise for thinking models)",
    )
    parser.add_argument(
        "--qtype",
        default=None,
        help="evaluate only this question type (e.g. count_above)",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="suffix for the results filename (avoid overwriting)",
    )
    parser.add_argument(
        "--task-ids",
        default=None,
        help="comma-separated task ids to evaluate (subset spot-check)",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=1.0,
        help="seconds between API calls (rate-limit friendly)",
    )
    args = parser.parse_args()

    api_key = ""
    if args.api_key_file and os.path.exists(args.api_key_file):
        api_key = Path(args.api_key_file).read_text(encoding="utf-8").strip()
    if not api_key:
        api_key = os.environ.get(args.api_key_env, "")
    if not api_key:
        print(f"ERROR: set {args.api_key_env} to call the model.")
        return 2

    dataset = Path(args.dataset)
    tasks = load_tasks(dataset, args.limit)
    if args.task_ids:
        wanted = {x.strip() for x in args.task_ids.split(",")}
        tasks = [t for t in tasks if t["task_id"] in wanted]
    records = []
    by_type: dict[str, list[bool]] = {}
    for t in tasks:
        questions = json.loads((dataset / "questions" / f"{t['task_id']}.json").read_text())
        if args.qtype:
            questions = [q for q in questions if q["type"] == args.qtype]
        for q in questions:
            answer = ask_model(
                args.base_url, api_key, args.model, q["question"], dataset / t["image"],
                max_tokens=args.max_tokens,
            )
            ok = score(q, answer)
            by_type.setdefault(q["type"], []).append(ok)
            records.append(
                {"qid": q["qid"], "type": q["type"], "correct": ok,
                 "expected": q["answer"], "raw": answer[:300]}
            )
            print(f"{'PASS' if ok else 'FAIL'}  {q['qid']}  expected={q['answer']!r} raw={answer[:60]!r}")
            time.sleep(args.sleep)

    summary = {
        "model": args.model,
        "n_questions": len(records),
        "overall_accuracy": round(sum(r["correct"] for r in records) / max(1, len(records)), 4),
        "by_type": {
            k: {"n": len(v), "accuracy": round(sum(v) / len(v), 4)} for k, v in by_type.items()
        },
    }
    out = dataset / "results"
    out.mkdir(exist_ok=True)
    suffix = f"-{args.tag}" if args.tag else ""
    (out / f"{args.model.replace('/', '_')}{suffix}.json").write_text(
        json.dumps({"summary": summary, "records": records}, indent=2)
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
