#!/usr/bin/env python3
"""
Render the hackathon demo video (1080p mp4) from real project evidence.
Silent, text-driven, dark theme — upload to YouTube (unlisted) or Drive.

Usage: python pipeline/make_demo_video.py   (needs ffmpeg on PATH)
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "videos"
W, H = 1920, 1080
BG = (13, 18, 30)
FG = (232, 236, 244)
ACCENT = (124, 196, 255)
GREEN = (125, 255, 176)
GOLD = (255, 210, 125)
RED = (255, 157, 125)
GREY = (157, 176, 208)
PANEL = (24, 35, 56)

FONT = "consola.ttf"


def load_font(size, bold=False):
    name = "consolab.ttf" if bold else FONT
    try:
        return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
    except OSError:
        return ImageFont.load_default()


def frame(lines, title=None, accent_line=None):
    """lines: list of (text, color, size, bold)."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 90
    if title:
        f = load_font(54, bold=True)
        d.text((100, y), title, font=f, fill=ACCENT)
        d.line((100, y + 78, W - 100, y + 78), fill=(42, 58, 92), width=2)
        y += 120
    for text, color, size, bold in lines:
        f = load_font(size, bold=bold)
        d.text((110, y), text, font=f, fill=color)
        y += int(size * 1.55)
    if accent_line:
        f = load_font(40, bold=True)
        w = d.textlength(accent_line, font=f)
        d.rectangle((90, H - 150, 110 + w + 30, H - 90), fill=PANEL)
        d.text((110, H - 140), accent_line, font=f, fill=GREEN)
    return img


def bullets(items, size=40):
    return [(f"•  {t}", c, size, b) for (t, c, b) in items]


SCENES = []  # (seconds, frame)


def add(sec, title, lines, accent=None):
    SCENES.append((sec, frame(lines, title, accent)))


add(5, "Coding Task Factory", [
    ("Innodata AI Hackathon — Evaluation Task Generation", GREY, 42, False),
    ("", FG, 20, False),
    ("One reusable strategy. Validated Harbor v0.25.x task packages.", FG, 44, True),
    ("Chart-Understanding Benchmark with model-independent ground truth.", GREY, 38, False),
], accent="github.com/piyushmakhija28/innodata-ai-hackathon")

add(6, "The problem", bullets([
    ("AI coding systems need a steady supply of realistic feature tasks", FG, False),
    ("Hand-written tasks: don't scale, leak, no reference implementation", RED, False),
    ("Missing: tests that detect the missing feature AND protect", GREY, False),
    ("      existing behaviour", GREY, False),
], 42), accent="So we automated task creation itself")

add(7, "Coding Task Factory — one cycle per task", [
    ("feature spec (3 files)", GOLD, 40, True),
    ("   spec.py        anchor-based edits  = reference implementation", FG, 36, False),
    ("   instruction.md agent-facing requirements", FG, 36, False),
    ("   test_outputs.py feature tests", FG, 36, False),
    ("", FG, 16, False),
    ("git archive snapshot (pinned commit) -> apply edits -> difflib", GREY, 36, False),
    ("                                    = reference patch", GOLD, 36, True),
    ("", FG, 16, False),
    ("+ VALIDATION GATE: reference PASSES, pristine baseline FAILS", GREEN, 40, True),
], accent="broken specs are rejected before they ship")

add(6, "Every package conforms to Harbor v0.25.x", bullets([
    ("task.toml            (official JSON schema - validated 5/5)", FG, False),
    ("instruction.md       (agent-facing requirements)", FG, False),
    ("environment/Dockerfile + repo snapshot (offline, LF-canonical)", FG, False),
    ("solution/solve.sh    (reference implementation patch)", FG, False),
    ("tests/test.sh        (verifier -> /logs/verifier/reward.txt)", FG, False),
], 40), accent="5 task packages on pallets/click @ 8.1.8")

add(6, "Generated tasks", bullets([
    ("click-format-size        click.format_size()          easy", FG, False),
    ("click-truncate           click.truncate()             easy", FG, False),
    ("click-bytesize-type      ByteSize param type          medium", FG, False),
    ("click-timespan-type      TimeSpan param type          medium", FG, False),
    ("click-hidden-arguments   hidden=True for arguments    medium", FG, False),
], 42), accent="each identifies its starting repo version in 3 places")

add(7, "Evidence: official Harbor CLI v0.25.0", [
    ("$ harbor run -p tasks/click-format-size -a nop    -e docker --yes", GREY, 34, False),
    ("  Mean: 0.000            <- feature tests detect the gap", RED, 38, True),
    ("", FG, 14, False),
    ("$ harbor run -p tasks/click-format-size -a oracle -e docker --yes", GREY, 34, False),
    ("  Mean: 1.000            <- reference implementation passes", GREEN, 38, True),
    ("", FG, 14, False),
    ("5 tasks x 2 agents = 10/10 trials PASS", GOLD, 42, True),
], accent="docker executor, built-in agents, zero modifications")

add(7, "Evidence: deeper than demos", bullets([
    ("Mutation testing: 3 subtly-wrong implementations -> 3/3 caught", GREEN, False),
    ("Full upstream click suite with reference applied: 628 passed, 0 failures", GREEN, False),
    ("Official Harbor JSON Schema: 5/5 task.toml valid", GREEN, False),
    ("Independent implementations from instructions alone: pass", GREEN, False),
    ("  -> requirements achievable, tests not overfitted", GREY, False),
    ("Determinism: regeneration is byte-identical (37/37 files)", GREEN, False),
], 40), accent="production-grade validation, not smoke tests")

add(7, "Challenge 2: Chart-Understanding Benchmark", [
    ("Application: analyst agents reading business dashboards", FG, 40, False),
    ("Wrong readings -> wrong decisions. Hard ground truth.", GREY, 36, False),
    ("", FG, 16, False),
    ("60 + 12 synthetic charts (bar / line / pie / stacked)", GOLD, 40, True),
    ("249 + 24 questions, 5 capability axes", GOLD, 40, True),
    ("", FG, 16, False),
    ("Ground truth from the rendering data table - BEFORE any model", FG, 38, True),
    ("runs. Independently re-verified: 0 problems.", GREEN, 38, True),
], accent="model-independent, auditable answers")

add(8, "The fairness audit (our differentiator)", [
    ("1. First pass: count_above scored 78% / 81% - 'models can't count'", RED, 38, True),
    ("2. Margin audit: 10 of 32 items had values within 2% of threshold", GOLD, 38, True),
    ("   - visually ambiguous for ANY reader", GREY, 34, False),
    ("3. Fix: thresholds regenerated with >=5% guaranteed separation", FG, 38, True),
    ("4. Re-measure both models on corrected items", FG, 38, True),
    ("", FG, 12, False),
    ("count_above: 78% -> 94%   and   81% -> 91%", GREEN, 44, True),
], accent="audit item margins BEFORE claiming model weakness")

add(8, "Evaluation results (full dataset, 249/249 each)", [
    ("                          read  max  avg  trend count | overall", GREY, 34, True),
    ("gemini-3.1-flash-lite     100%  100% 100%  96%   91%  |  98.0%", GREEN, 38, True),
    ("gemini-3.5-flash-lite     100%  100%  95%  92%   94%  |  96.4%", FG, 38, True),
    ("gemini-3.5-flash (20q)    spot-check on larger tier: 20/20", GREY, 34, False),
    ("", FG, 12, False),
    ("chance floor: 16.3%  |  extension pack (pie/stacked): 95.8% both", GREY, 34, False),
], accent="0 API errors across 500+ graded questions")

add(6, "Robust findings", bullets([
    ("Trend-direction flips on small changes - BOTH model generations", GOLD, False),
    ("Residual off-by-one counting on well-separated items", FG, False),
    ("Verbosity breaks strict machine-readable extraction", FG, False),
    ("  (older model 3 fails, newer model 0)", GREY, False),
], 40), accent="single-value benchmarks would have found none of this")

add(6, "Everything is reproducible", bullets([
    ("python pipeline/generate_tasks.py      # tasks + validation gate", FG, False),
    ("python pipeline/validate_tasks.py      # docker trials", FG, False),
    ("harbor run -p tasks/<id> -a oracle -e docker --yes", FG, False),
    ("python pipeline/visual/generate_dataset.py --verify-only", FG, False),
    ("python pipeline/visual/eval_model.py --model <any> ...", FG, False),
], 38), accent="seeded, pinned, byte-identical")

add(5, "Thank you", [
    ("Two challenges. Two validated pipelines. Real evidence for every claim.", FG, 42, True),
    ("", FG, 16, False),
    ("github.com/piyushmakhija28/innodata-ai-hackathon", ACCENT, 40, True),
    ("docs/REPORT.md  -  docs/DECK-OUTLINE.md  -  docs/REQUIREMENTS-TRACEABILITY.md", GREY, 32, False),
], accent="Innodata AI Hackathon")


def main() -> int:
    if shutil.which("ffmpeg") is None:
        print("ffmpeg not found on PATH")
        return 2
    OUT_DIR.mkdir(exist_ok=True)
    frames_dir = OUT_DIR / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir()
    fps = 2
    total = sum(sec for sec, _ in SCENES)
    elapsed = 0.0
    n = 0
    for si, (sec, img) in enumerate(SCENES):
        k = int(sec * fps)
        for j in range(k):
            fr = img.copy()
            # fade-in on the first two frames of each scene
            if j < 2:
                alpha = 0.35 + 0.325 * j  # 0.35 -> 0.675 -> 1.0
                black = Image.new("RGB", fr.size, (0, 0, 0))
                fr = Image.blend(black, fr, alpha)
            d = ImageDraw.Draw(fr)
            # progress bar
            d.rectangle((0, H - 12, W, H), fill=(30, 40, 64))
            done = int(W * (elapsed + j / fps) / total)
            d.rectangle((0, H - 12, done, H), fill=ACCENT)
            fr.save(frames_dir / f"f{n:04d}.png")
            n += 1
        elapsed += sec
    out = OUT_DIR / "innodata-demo.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-framerate", str(fps), "-i", str(frames_dir / "f%04d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", str(out)],
        capture_output=True, check=True)
    shutil.rmtree(frames_dir)
    print(f"video: {out} ({out.stat().st_size // 1024} KB, ~{n // fps}s at {fps} fps source)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
