#!/usr/bin/env python3
"""
Innodata AI Hackathon — task validation harness (docker).

Emulates a Harbor trial for every generated task package, twice:

  Phase UNSOLVED  — pristine environment, verifier only.
                    Expected reward: 0  (feature tests detect the gap)
  Phase SOLVED    — reference solution applied (solution/solve.sh), then verifier.
                    Expected reward: 1  (reference implementation satisfies
                    the requirements, regression checks still green)

A task package passes validation only when UNSOLVED==0 and SOLVED==1.
This is the "validation evidence" for the hackathon report: implementations
satisfy the requirements, feature tests detect missing behaviour, and the
regression subset protects existing functionality.

Usage:
    python pipeline/validate_tasks.py [--only SPEC_ID] [--keep]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
IMAGE_PREFIX = "innodata-hack"


def sh(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def docker(*args, **kw) -> subprocess.CompletedProcess:
    return sh(["docker", *args], **kw)


def docker_ok() -> bool:
    return docker("info", "--format", "{{.ServerVersion}}").returncode == 0


def run_trial(task_dir: Path, image: str, solved: bool) -> dict:
    """One harbor-style trial: start env -> (solve) -> verify -> reward."""
    container = f"{task_dir.name}-{'solved' if solved else 'unsolved'}"
    docker("rm", "-f", container, check=False)
    r = docker("create", "--name", container, image, "sleep", "3600")
    if r.returncode != 0:
        return {"reward": None, "error": f"create failed: {r.stderr}"}
    docker("start", container)

    if solved:
        sol = docker("cp", str(task_dir / "solution/."), f"{container}:/solution")
        if sol.returncode != 0:
            return {"reward": None, "error": f"solution copy failed: {sol.stderr}"}
        run = docker("exec", "-w", "/app/repo", container, "bash", "/solution/solve.sh")
        if run.returncode != 0:
            return {"reward": None, "error": f"solve.sh failed:\n{run.stdout}\n{run.stderr}"}

    t = docker("cp", str(task_dir / "tests/."), f"{container}:/tests")
    if t.returncode != 0:
        return {"reward": None, "error": f"tests copy failed: {t.stderr}"}
    run = docker("exec", "-w", "/app/repo", container, "bash", "/tests/test.sh")
    output = run.stdout + run.stderr

    reward_file = docker("exec", container, "cat", "/logs/verifier/reward.txt")
    try:
        reward = int(reward_file.stdout.strip())
    except ValueError:
        reward = None
    docker("rm", "-f", container, check=False)
    return {"reward": reward, "log_tail": "\n".join(output.strip().splitlines()[-15:])}


def validate_task(task_dir: Path, keep: bool = False) -> dict:
    image = f"{IMAGE_PREFIX}:{task_dir.name}"
    result = {"task": task_dir.name}

    if docker("image", "inspect", image, check=False).returncode != 0:
        build = docker(
            "build", "-t", image, "--rm", str(task_dir / "environment")
        )
        if build.returncode != 0:
            result["error"] = f"image build failed:\n{build.stderr[-2000:]}"
            return result

    unsolved = run_trial(task_dir, image, solved=False)
    solved = run_trial(task_dir, image, solved=True)
    result["unsolved_reward"] = unsolved["reward"]
    result["solved_reward"] = solved["reward"]
    result["passed"] = unsolved["reward"] == 0 and solved["reward"] == 1
    if not result["passed"]:
        result["unsolved_log"] = unsolved.get("log_tail", "")
        result["solved_log"] = solved.get("log_tail", "")
        if "error" in unsolved:
            result["unsolved_error"] = unsolved["error"]
        if "error" in solved:
            result["solved_error"] = solved["error"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=None)
    parser.add_argument("--keep", action="store_true", help="keep built images")
    args = parser.parse_args()

    if not docker_ok():
        print("ERROR: docker daemon is not running (start Docker Desktop).")
        return 2

    task_dirs = sorted(p for p in TASKS_DIR.iterdir() if p.is_dir())
    if args.only:
        task_dirs = [p for p in task_dirs if p.name == args.only]

    results = []
    for task_dir in task_dirs:
        print(f"[trial] {task_dir.name}: building image + running 2 trials ...")
        res = validate_task(task_dir)
        results.append(res)
        status = "PASS" if res.get("passed") else "FAIL"
        print(
            f"  [{status}] unsolved_reward={res.get('unsolved_reward')} "
            f"solved_reward={res.get('solved_reward')}"
        )
        if not res.get("passed") and "error" in res:
            print("  " + res["error"][:1500])

    (TASKS_DIR / "validation-results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )

    if not args.keep:
        for res in results:
            docker("rmi", "-f", f"{IMAGE_PREFIX}:{res['task']}", check=False)

    ok = all(r.get("passed") for r in results)
    print(f"\n[summary] {sum(r.get('passed', False) for r in results)}/{len(results)} tasks validated")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
