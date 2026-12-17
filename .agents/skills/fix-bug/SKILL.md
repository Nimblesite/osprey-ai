---
name: fix-bug
description: "Fixes a bug test-first. Use when the user reports a bug, a wrong number or something broken."
---

# Fix a bug 🐛

1. 🔍 Reproduce: input → wrong output. Ask the real package for the right answer
2. 🧭 Is it the port, or the compiler? The same wrong result from a five-line program → file it on `Nimblesite/osprey`
3. 🧪 Add the case to the oracle and regenerate `expected.py`, then assert it in `tests/main.py`
4. 🔴 `make test ONLY="<name>"` must fail because of the bug
5. 🔧 Fix the cause with the smallest diff. 🟢 Rerun
6. 📋 Report cause, fix and test
