---
name: fix-bug
description: "Fixes a bug test-first. Use when the user reports a bug, a wrong number or something broken."
---

# Fix a bug 🐛

1. 🔍 Reproduce on the released compiler: `make test ONLY="<name>"`. State input → wrong output; ask the real package for the right answer
2. 🧭 Is it the port, or the compiler? The same wrong result from a five-line program → file it on `Nimblesite/osprey` with that repro
3. 🧪 Add the case to the oracle and regenerate `expected.py`, then assert it in `tests/main.py` (many inputs, many assertions). A script or gate bug → its case in `scripts/test_scripts.py` or `scripts/ci/*.test.mjs`
4. 🔴 Run only that test; it must fail because of the bug
5. 🔧 Fix the root cause with the smallest diff. ❌ change the test or loosen a tolerance to pass
6. 🟢 Rerun it, then the package it belongs to. ❌ `make ci` or a whole `make test` mid-item: they run in `/submit-pr`, alongside CI
7. 📋 Report cause, fix and test. Can't write a test → say why, fix anyway with a repro
