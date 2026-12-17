#!/usr/bin/env python3
"""Gate the line coverage scripts/test.py recorded: each package's own src lines against scripts/coverage-thresholds.json.

A missing report, a source file with functions that the report omits, or a package without a threshold fails
[PKG-COVERAGE-GATE]. Nothing is run again.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import suites

THRESHOLDS = suites.ROOT / "scripts/coverage-thresholds.json"


def measure(name: str, files: dict[str, dict]) -> tuple[int, int, list[str]]:
    source = suites.PACKAGES / name / "src"
    own = {
        Path(path).as_posix().split(f"packages/{name}/src/")[1]: body["lines"]
        for path, body in files.items()
        if f"packages/{name}/src/" in Path(path).as_posix()
    }
    wanted = {path.relative_to(source).as_posix() for path in source.rglob("*.py") if re.search(r"^\s*def ", path.read_text(encoding="utf-8"), re.MULTILINE)}
    counts = [count for lines in own.values() for count in lines.values()]
    return sum(count > 0 for count in counts), len(counts), sorted(wanted - own.keys())


def check(name: str, floor: float) -> list[str]:
    report = suites.ROOT / f"target/coverage/{name}.json"
    if not report.is_file():
        return [f"{name}: no coverage report"]
    hit, total, missing = measure(name, json.loads(report.read_text(encoding="utf-8"))["files"])
    percent = 100 * hit / total if total else 0.0
    print(f"{name:14} {percent:6.2f}%  floor {floor}%  ({hit}/{total} lines)")
    problems = [f"{name}: the report omits {', '.join(missing)}"] if missing else []
    return problems + ([] if percent >= floor else [f"{name}: {percent:.2f}% is below its {floor}% floor"])


def main() -> int:
    floors = json.loads(THRESHOLDS.read_text(encoding="utf-8"))["packages"]
    problems = [] if sorted(floors) == suites.packages() else [f"{THRESHOLDS.name} must list exactly the packages: {suites.packages()}"]
    for name, floor in sorted(floors.items()):
        problems += check(name, floor)
    print("\n".join(problems), file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
