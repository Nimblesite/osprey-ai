#!/usr/bin/env python3
"""Run the suites on the released compiler: every package, application port and the Qwen model, under GC and ARC.

Each run must print its golden byte for byte, prove positive passing assertions and, under ARC, exit with zero live
objects [PORT-SUITE]. The GC run of a package also records line coverage for scripts/coverage.py.

    scripts/test.py --compiler BIN [--only numpy torch] [--workers 4] [--device metal] [--skip qwen]
"""

from __future__ import annotations

import argparse
import shutil
import sys
from functools import partial
from pathlib import Path

import suites

COVERAGE = suites.ROOT / "target/coverage"


def jobs(compiler: Path, only: list[str], skip: list[str], device: str) -> list[tuple[str, object]]:
    named = [("packages", name) for name in suites.packages()]
    named += [("ports", path.parent.name) for path in sorted((suites.EXAMPLES / "python/ports").glob("*/osprey.toml"))]
    named += [("qwen", "qwen")]
    unknown = set(only + skip) - {name for _, name in named}
    if unknown:
        raise SystemExit(f"no such suite: {', '.join(sorted(unknown))}")
    found = []
    for kind, name in named:
        if (only and name not in only) or name in skip:
            continue
        for memory in suites.MEMORIES:
            report = COVERAGE / f"{name}.json" if kind == "packages" and memory == "gc" else None
            found.append((f"{kind}/{name} [{memory}]", partial(suites.run, compiler, suites.suite(kind, name), memory, report, device)))
    return sorted(found, key=lambda job: job[0].split("/")[1].split()[0] not in suites.SLOWEST)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--skip", nargs="*", default=[])
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--device", default="host", choices=("host", "metal", "opencl"))
    args = parser.parse_args()
    if not args.only:
        shutil.rmtree(COVERAGE, ignore_errors=True)
    COVERAGE.mkdir(parents=True, exist_ok=True)
    return 1 if suites.run_all(jobs(args.compiler.resolve(), args.only, args.skip, args.device), args.workers) else 0


if __name__ == "__main__":
    sys.exit(main())
