#!/usr/bin/env python3
"""
Innodata AI Hackathon — automated Harbor task-generation pipeline.

Strategy ("spec-driven patch synthesis"):
  1. A curated catalog of feature specs (pipeline/specs/*) describes, for a
     pinned baseline of the target repository:
       - a realistic feature request (instruction.md)
       - a set of automated feature tests (test_outputs.py)
       - an anchor-based edit program that implements the feature
         (the *reference implementation*, applied to a pristine snapshot)
  2. The generator applies the edits to a pristine snapshot of the repo
     (extracted from `git archive`, so line endings are canonical LF),
     synthesizes a unified diff = the reference patch, and emits a complete
     Harbor task package per Harbor v0.25.x task interface:
       task.toml, instruction.md, environment/, solution/, tests/
  3. Before emitting a package, the generator *validates the spec*:
       - reference implementation must PASS feature + regression tests
       - pristine baseline must FAIL the feature tests
     Specs that fail validation are not emitted.

Usage:
    python pipeline/generate_tasks.py [--only SPEC_ID] [--skip-validation]
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_DIR = ROOT / "repos" / "click"
BASELINE_COMMIT = "934813e4d421071a1b3db3973c02fe2721359a6e"
BASELINE_VERSION = "click 8.1.8"
TASKS_DIR = ROOT / "tasks"
SPECS_DIR = Path(__file__).resolve().parent / "specs"
SCRATCH_DIR = ROOT / ".pipeline-scratch"

PY = ROOT / ".venv-validate"  # dedicated validation venv (pytest only, NO click)

DESELECT_WINDOWS = ["tests/test_utils.py::test_filename_formatting"]

DOCKERFILE_TEMPLATE = """\
FROM python:3.11-slim

# Tools required by the verifier (patch applies the reference solution)
RUN apt-get update \\
    && apt-get install -y --no-install-recommends patch \\
    && rm -rf /var/lib/apt/lists/*

# Baseline repository snapshot: {repo} @ {commit}
WORKDIR /app
COPY repo.tar.gz /tmp/repo.tar.gz
RUN tar -xzf /tmp/repo.tar.gz -C /app && rm /tmp/repo.tar.gz

WORKDIR /app/repo
# NOTE: pytest is pinned: click 8.1.8's conftest is incompatible with pytest >= 9
RUN pip install --no-cache-dir pytest==8.3.4 \\
    && pip install --no-cache-dir -e .
"""

TEST_SH_TEMPLATE = """\
#!/bin/bash
# Harbor verifier: runs the feature tests plus a regression subset of the
# repository's own suite, then writes the reward to /logs/verifier/reward.txt.
set -u
mkdir -p /logs/verifier

TEST_DIR="/tests"
if [ ! -f "$TEST_DIR/test_outputs.py" ]; then
    TEST_DIR="$(cd "$(dirname "$0")" && pwd)"
fi
cp "$TEST_DIR/test_outputs.py" /app/repo/tests/test_outputs.py

cd /app/repo
python -m pytest tests/test_outputs.py {regression} -q \\
    > /logs/verifier/pytest-output.log 2>&1
STATUS=$?
tail -n 40 /logs/verifier/pytest-output.log

if [ "$STATUS" -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
echo "verifier reward: $(cat /logs/verifier/reward.txt)"
exit 0
"""


def run(cmd, cwd=None, env=None, check=True):
    proc = subprocess.run(
        cmd, cwd=cwd, env=env, capture_output=True, text=True, shell=False
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"command failed ({proc.returncode}): {' '.join(map(str, cmd))}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def load_spec(spec_dir: Path):
    spec_file = spec_dir / "spec.py"
    spec = importlib.util.spec_from_file_location(f"spec_{spec_dir.name}", spec_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {
        "id": mod.ID,
        "title": mod.TITLE,
        "difficulty": mod.DIFFICULTY,
        "category": mod.CATEGORY,
        "tags": mod.TAGS,
        "regression_tests": mod.REGRESSION_TESTS,
        "edits": mod.EDITS,
        "dir": spec_dir,
    }


def snapshot_baseline(out_tar: Path) -> None:
    """Create a canonical LF snapshot of the baseline repo via git archive."""
    out_tar.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            "git",
            "-C",
            str(REPO_DIR),
            "archive",
            "--format=tar.gz",
            f"--prefix=repo/",
            "-o",
            str(out_tar),
            BASELINE_COMMIT,
        ]
    )


def extract_snapshot(tar_path: Path, dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(tar_path) as tf:
        tf.extractall(dest)
    return dest / "repo"


def apply_edits(repo_root: Path, edits: list) -> None:
    for i, edit in enumerate(edits):
        f = repo_root / edit["file"]
        text = f.read_text(encoding="utf-8")
        anchor = edit["anchor"]
        payload = edit["payload"]
        position = edit.get("position", "before")
        count = text.count(anchor)
        if count != 1:
            raise RuntimeError(
                f"spec edit #{i} for {edit['file']}: anchor appears {count}x "
                f"(must be exactly 1):\n{anchor!r}"
            )
        if position == "before":
            new = text.replace(anchor, payload.rstrip("\n") + "\n\n" + anchor, 1)
        elif position == "after":
            new = text.replace(anchor, anchor + "\n" + payload.strip("\n"), 1)
        elif position == "replace":
            new = text.replace(anchor, payload, 1)
        else:
            raise RuntimeError(f"unknown position {position!r}")
        f.write_text(new, encoding="utf-8", newline="\n")


def synthesize_patch(orig_root: Path, edited_root: Path) -> str:
    """Unified diff (a/ b/ prefixes) between pristine snapshot and edits."""
    orig_files = sorted(p.relative_to(orig_root) for p in orig_root.rglob("*") if p.is_file())
    patch_parts = []
    for rel in orig_files:
        try:
            a = (orig_root / rel).read_text(encoding="utf-8").splitlines(keepends=True)
            b = (edited_root / rel).read_text(encoding="utf-8").splitlines(keepends=True)
        except UnicodeDecodeError:
            continue  # binary file, never part of a source patch
        if a == b:
            continue
        diff = difflib.unified_diff(
            a,
            b,
            fromfile=f"a/{rel.as_posix()}",
            tofile=f"b/{rel.as_posix()}",
        )
        patch_parts.append("".join(diff))
    return "\n".join(patch_parts) if patch_parts else ""


def ensure_validation_venv() -> str:
    """Create a venv with pytest (no click) so PYTHONPATH cleanly wins."""
    py = PY / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = PY / ".ok"
    if not marker.exists():
        if not py.exists():
            run([sys.executable, "-m", "venv", str(PY)])
        run([str(py), "-m", "pip", "install", "-q", "pytest==8.3.4"])
        marker.write_text("ok")
    return str(py)


def run_pytest(test_paths, pythonpath: Path | None, cwd: Path):
    env = dict(os.environ)
    if pythonpath is not None:
        env["PYTHONPATH"] = str(pythonpath)
    else:
        env.pop("PYTHONPATH", None)
    cmd = [
        ensure_validation_venv(),
        "-m",
        "pytest",
        *test_paths,
        "-q",
        "--no-header",
        "-p",
        "no:cacheprovider",
    ]
    if os.name == "nt":
        for d in DESELECT_WINDOWS:
            if d.split("::")[0] in test_paths:
                cmd.extend(["--deselect", d])
    proc = run(cmd, cwd=cwd, env=env, check=False)
    return proc.returncode, proc.stdout + proc.stderr


def validate_spec(spec: dict, snapshot_tar: Path) -> dict:
    """Two-sided validation: reference passes, baseline fails feature tests."""
    results = {}
    scratch = SCRATCH_DIR / spec["id"]
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)

    # 1. reference implementation must pass feature + regression tests
    edited = extract_snapshot(snapshot_tar, scratch / "edited")
    apply_edits(edited, spec["edits"])
    test_file = spec["dir"] / "test_outputs.py"
    tmp_test_dir = scratch / "feat-tests"
    tmp_test_dir.mkdir()
    shutil.copy(test_file, tmp_test_dir / "test_outputs.py")
    rc, out = run_pytest(
        [str(tmp_test_dir / "test_outputs.py"), *spec["regression_tests"]],
        pythonpath=edited / "src",
        cwd=edited,
    )
    results["reference_passes"] = rc == 0
    results["reference_log_tail"] = "\n".join(out.strip().splitlines()[-8:])

    # 2. pristine baseline must FAIL the feature tests (tests detect the gap)
    baseline = extract_snapshot(snapshot_tar, scratch / "baseline")
    rc2, out2 = run_pytest(
        [str(tmp_test_dir / "test_outputs.py")],
        pythonpath=baseline / "src",
        cwd=baseline,
    )
    results["baseline_fails_feature_tests"] = rc2 != 0
    results["baseline_log_tail"] = "\n".join(out2.strip().splitlines()[-4:])

    results["reference_patch"] = synthesize_patch(baseline, edited)
    shutil.rmtree(scratch, ignore_errors=True)
    return results


def build_task_package(spec: dict, validation: dict, snapshot_tar: Path) -> Path:
    task_dir = TASKS_DIR / spec["id"]
    if task_dir.exists():
        shutil.rmtree(task_dir)
    (task_dir / "environment").mkdir(parents=True)
    (task_dir / "solution").mkdir(parents=True)
    (task_dir / "tests").mkdir(parents=True)

    # instruction.md
    shutil.copy(spec["dir"] / "instruction.md", task_dir / "instruction.md")

    # task.toml
    tags = ", ".join(f'"{t}"' for t in spec["tags"] + [BASELINE_VERSION, BASELINE_COMMIT])
    task_toml = f'''\
version = "1.0"

[metadata]
author_name = "Innodata AI Hackathon Team"
author_email = "team@example.com"
difficulty = "{spec["difficulty"]}"
difficulty_explanation = "Feature-development task on {BASELINE_VERSION} at pinned baseline {BASELINE_COMMIT[:12]}; generated by the automated spec-driven pipeline."
category = "{spec["category"]}"
tags = [{tags}]

[verifier]
timeout_sec = 600.0

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 900.0
cpus = 1
memory_mb = 2048
storage_mb = 10240
'''
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8", newline="\n")

    # environment/
    dockerfile = DOCKERFILE_TEMPLATE.format(
        repo="pallets/click", commit=BASELINE_COMMIT
    )
    (task_dir / "environment" / "Dockerfile").write_text(dockerfile, encoding="utf-8", newline="\n")
    shutil.copy(snapshot_tar, task_dir / "environment" / "repo.tar.gz")

    # solution/ — reference implementation as a self-contained solve.sh
    patch = validation["reference_patch"]
    solve_sh = (
        "#!/bin/bash\n"
        "# Reference solution: applies the generated reference patch for\n"
        f"# feature '{spec['title']}' on {BASELINE_VERSION} @ {BASELINE_COMMIT[:12]}.\n"
        "set -euo pipefail\n"
        "cd /app/repo\n"
        "patch -p1 <<'HARBOR_REFERENCE_PATCH_EOF'\n"
        f"{patch}\n"
        "HARBOR_REFERENCE_PATCH_EOF\n"
    )
    (task_dir / "solution" / "solve.sh").write_text(solve_sh, encoding="utf-8", newline="\n")

    # tests/
    regression = " ".join(spec["regression_tests"])
    test_sh = TEST_SH_TEMPLATE.format(regression=regression)
    (task_dir / "tests" / "test.sh").write_text(test_sh, encoding="utf-8", newline="\n")
    shutil.copy(spec["dir"] / "test_outputs.py", task_dir / "tests" / "test_outputs.py")

    # manifest
    manifest = {
        "task_id": spec["id"],
        "title": spec["title"],
        "repository": "pallets/click",
        "baseline_version": BASELINE_VERSION,
        "baseline_commit": BASELINE_COMMIT,
        "harbor_schema": "task interface v0.25.x (task.toml / instruction.md / environment / solution / tests)",
        "validation": {
            "reference_implementation_passes_tests": validation["reference_passes"],
            "baseline_fails_feature_tests": validation["baseline_fails_feature_tests"],
            "regression_suite": spec["regression_tests"],
        },
    }
    (task_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return task_dir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=None, help="generate a single spec id")
    parser.add_argument("--skip-validation", action="store_true")
    args = parser.parse_args()

    snapshot_tar = SCRATCH_DIR / "baseline.tar.gz"
    snapshot_baseline(snapshot_tar)
    print(f"[snapshot] {REPO_DIR.name} @ {BASELINE_COMMIT[:12]} -> {snapshot_tar}")

    spec_dirs = sorted(p for p in SPECS_DIR.iterdir() if p.is_dir())
    generated, rejected = [], []
    for spec_dir in spec_dirs:
        spec = load_spec(spec_dir)
        if args.only and spec["id"] != args.only:
            continue
        print(f"[spec] {spec['id']} — {spec['title']}")
        if args.skip_validation:
            validation = {"reference_patch": "", "reference_passes": None,
                          "baseline_fails_feature_tests": None}
        else:
            validation = validate_spec(spec, snapshot_tar)
            ok = validation["reference_passes"] and validation["baseline_fails_feature_tests"]
            if not ok:
                rejected.append(spec["id"])
                print(f"  [REJECT] reference_passes={validation['reference_passes']} "
                      f"baseline_fails={validation['baseline_fails_feature_tests']}")
                print("  tail:\n" + validation["reference_log_tail"])
                continue
            print("  [ok] reference passes feature+regression; baseline fails feature tests")
        task_dir = build_task_package(spec, validation, snapshot_tar)
        generated.append(task_dir)
        print(f"  [emit] {task_dir.relative_to(ROOT)}")

    (TASKS_DIR).mkdir(exist_ok=True)
    index = {
        "pipeline": "spec-driven patch synthesis",
        "baseline_repository": "https://github.com/pallets/click",
        "baseline_version": BASELINE_VERSION,
        "baseline_commit": BASELINE_COMMIT,
        "tasks": [
            {
                "id": p.name,
                "path": str(p.relative_to(ROOT)).replace("\\", "/"),
            }
            for p in generated
        ],
        "rejected_specs": rejected,
    }
    (TASKS_DIR / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(f"\n[done] generated {len(generated)} task package(s), rejected {len(rejected)}")
    return 0 if not rejected else 1


if __name__ == "__main__":
    sys.exit(main())
