#!/usr/bin/env python3
"""The gates must fail when they should: each case breaks one thing in a copy and expects the gate to name it."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import coverage
import suites

spec = importlib.util.spec_from_file_location("check_packages", Path(__file__).with_name("check-packages.py"))
check_packages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_packages)

GOLDEN = "ok adds\nok wraps\n2 passed, 0 failed\n"


class Oracles(unittest.TestCase):
    def test_only_positive_counted_assertions_prove_a_run(self):
        self.assertEqual(suites.oracle_problems(GOLDEN), [])
        self.assertEqual(suites.oracle_problems("1..1\nok 1 - app\n# tests=1 passed=1 failed=0 skipped=0\n"), [])
        for text in (
            "",
            "0 passed, 0 failed\n",
            "ok a\n2 passed, 0 failed\n",
            "ok a\nFAIL b\n1 passed, 0 failed\n",
            "ok a\n1 passed, 1 failed\n",
            "1..0\n# tests=0 passed=0 failed=0 skipped=0\n",
            "ok 1\nnot ok 2\n# tests=2 passed=1 failed=1 skipped=0\n",
        ):
            with self.subTest(text=text):
                self.assertTrue(suites.oracle_problems(text))

    def test_a_run_needs_its_golden_a_zero_exit_and_one_clean_arc_sentinel(self):
        clean = "[osp-arc] exit: 0 live objects, 0 KiB\n"
        cases = [
            (0, GOLDEN, "", "gc", 0),
            (1, GOLDEN, "", "gc", 1),
            (0, GOLDEN + "x\n", "", "gc", 2),
            (0, GOLDEN, clean, "arc", 0),
            (0, GOLDEN, "", "arc", 1),
            (0, GOLDEN, clean * 2, "arc", 1),
            (0, GOLDEN, clean.replace("0 live", "3 live"), "arc", 1),
        ]
        for code, stdout, stderr, memory, wanted in cases:
            with self.subTest(code=code, stderr=stderr, memory=memory):
                result = subprocess.CompletedProcess([], code, stdout, stderr)
                self.assertEqual(len(suites.result_problems(result, GOLDEN, memory)), wanted)


class Packages(unittest.TestCase):
    def broken(self, name, path, change):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            shutil.copytree(suites.PACKAGES / name, base / name)
            audit = check_packages.json.loads((suites.PACKAGES / "license-audit.json").read_text())
            audit["packages"] = {name: audit["packages"][name]}
            (base / "license-audit.json").write_text(check_packages.json.dumps(audit))
            self.assertEqual(check_packages.problems_in(base, [name]), [])
            target = base / name / path
            target.parent.mkdir(exist_ok=True)
            target.write_text(change(target.read_text() if target.exists() else ""))
            return "\n".join(check_packages.problems_in(base, [name]))

    def test_every_broken_package_is_named(self):
        cases = [
            ("scipy", "NOTICE.md", lambda t: t.replace("(C) Copyright John Maddock 2006.", ""), "lost the credit"),
            ("numpy", "LICENSE", lambda t: t + "Copyright (c) 2026 Another Holder\n", "must name only"),
            ("einops", "LICENSES/extra.txt", lambda _: "unreviewed", "nobody reviewed"),
            ("numpy", "src/math.py", lambda t: t.removeprefix(check_packages.MARKER), "must begin with"),
            ("torch", "tests/expected.py", lambda _: check_packages.MARKER + "\n", "was not written by"),
            ("torch", "src/extra.py", lambda _: check_packages.MARKER + '\n__all__ = ["never_tested"]\n', "never_tested"),
            ("torch", "tests/expected_output.txt", lambda t: t.replace("0 failed", "1 failed"), "no proof"),
            ("torch", "osprey.toml", lambda t: t.replace("@osprey/torch", "@osprey/other"), "must name @osprey"),
        ]
        for name, path, change, wanted in cases:
            with self.subTest(package=name, path=path):
                self.assertIn(wanted, self.broken(name, path, change))

    def test_an_unreviewed_package_fails(self):
        self.assertTrue(check_packages.problems_in(suites.PACKAGES, [*suites.packages(), "zz_new"]))


class Coverage(unittest.TestCase):
    def test_only_a_packages_own_lines_count_and_omitted_files_are_named(self):
        own = str(suites.PACKAGES / "torch/src/tensor.py")
        files = {own: {"lines": {"1": 3, "2": 0}}, str(suites.PACKAGES / "numpy/src/math.py"): {"lines": {"1": 0}}}
        hit, total, missing = coverage.measure("torch", files)
        self.assertEqual((hit, total), (1, 2))
        self.assertEqual(missing, ["autograd.py", "lr.py", "optim.py"])


if __name__ == "__main__":
    unittest.main()
