---
name: ci-prep
description: "Runs this repository's CI locally and fixes what fails. Use before pushing, when CI is red, or when the user says 'fix ci'. Pass --failing to start from the GitHub logs."
---

# CI prep 🚦

1. 🔴 `--failing` → `gh run view <id> --log-failed`; note file, line, error
2. 📖 Read `.github/workflows/ci.yml`. ❌ assume the steps
3. 🏃 `make ci`. Fix the cause, rerun, move on
4. 🔧 ❌ suppressions, skipped tests, dropped assertions, looser tolerances, lower floors
5. 🐧 A step this machine cannot run → say so
6. 📋 Report each step: pass, fail or fixed
