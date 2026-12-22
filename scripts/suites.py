"""The Osprey suites this repository runs, and what a passing run must prove."""

from __future__ import annotations

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ROOT / "src/osprey/packages"
EXAMPLES = ROOT / "src/osprey/examples"
LAID = {"jinja2", "testing"}
"""Registry packages scripts/osprey-packages.sh lays here: gitignored, and tested where they live."""
MEMORIES = ("gc", "arc")
TIMEOUT = 600
COVERAGE_SUMMARY_LINES = 2


SLOWEST = ("faiss", "gguf", "tokenizers", "tiktoken", "qwen")
"""Suites that take longest to build and run. They start first, so none is left running alone at the end."""


def packages() -> list[str]:
    return sorted(path.parent.name for path in PACKAGES.glob("*/osprey.toml") if path.parent.name not in LAID)


def suite(kind: str, name: str) -> Path:
    return {"packages": PACKAGES / name / "tests", "ports": EXAMPLES / "python/ports" / name, "qwen": EXAMPLES / "llms/qwen/model/tests"}[kind]


def oracle_problems(text: str) -> list[str]:
    """A golden proves something only with positive passing assertions, every one counted, and no failure."""
    summary = re.search(r"^([1-9][0-9]*) passed, 0 failed\n?\Z", text, re.MULTILINE)
    tap = re.search(r"^# tests=([1-9][0-9]*) passed=\1 failed=0 skipped=0\n?\Z", text, re.MULTILINE)
    found = summary or tap
    passed = int(found[1]) if found else 0
    failed = re.search(r"^(?:FAIL(?: |$)|not ok(?: |$))", text, re.MULTILINE)
    count = len(re.findall(r"^ok ", text, re.MULTILINE))
    return [] if passed > 0 and passed == count and not failed else ["no proof of positive passing assertions and zero failures"]


def result_problems(result: subprocess.CompletedProcess[str], golden: str, memory: str) -> list[str]:
    problems = oracle_problems(result.stdout)
    if result.returncode:
        problems.append(f"exit {result.returncode}\n{result.stderr[-4000:]}")
    if result.stdout != golden:
        problems.append("stdout differs from expected_output.txt")
    if memory == "arc" and re.findall(r"^\[osp-arc\] exit: (\d+) live objects", result.stderr, re.MULTILINE) != ["0"]:
        problems.append("ARC did not exit with zero live objects exactly once")
    return problems


def execute(command: list[str], cwd: Path, device: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, OSPREY_ARC_DEBUG="1", OSPREY_GPU=device, OSPREY_GPU_TRACE="1")
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, encoding="utf-8", timeout=TIMEOUT, check=False)


def run(compiler: Path, directory: Path, memory: str, report: Path | None = None, device: str = "host") -> list[str]:
    """Run one suite under one memory backend; a `report` path makes the run also record line coverage."""
    command = [str(compiler), ".", "--run", "--quiet", f"--memory={memory}"]
    if report:
        command = [str(compiler), "test", ".", "--quiet", f"--memory={memory}", "--coverage-json", str(report)]
    try:
        result = execute(command, directory, device)
    except subprocess.TimeoutExpired:
        return [f"timed out after {TIMEOUT}s"]
    if report:
        result.stdout = "".join(result.stdout.splitlines(keepends=True)[:-COVERAGE_SUMMARY_LINES])
    problems = result_problems(result, (directory / "expected_output.txt").read_bytes().decode("utf-8"), memory)
    if device != "host" and not re.search(rf"^\[gpu\] {device}:.*completed dispatch", result.stderr, re.MULTILINE):
        problems.append(f"no {device} dispatch completed: the suite ran on the host")
    return problems


def run_all(jobs: list[tuple[str, object]], workers: int) -> int:
    """Run named checks in parallel; print one line each and return how many failed."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [(name, pool.submit(check)) for name, check in jobs]  # type: ignore[arg-type]
        failed = 0
        for name, future in futures:
            problems = future.result()
            failed += bool(problems)
            print(f"{'FAIL' if problems else 'PASS'} {name}" + "".join(f"\n  {problem}" for problem in problems), flush=True)
    print(f"{len(jobs)} checks, {failed} failed")
    return failed
