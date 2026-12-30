---
name: ci-prep
description: Runs this repo's full CI suite locally, split across agents and timed, alongside the PR's CI, and fixes what fails without ever holding a push. Use before pushing, while a PR's CI runs (/submit-pr), when CI is red, or when the user says "fix ci". Pass --failing to start from the GitHub logs.
---
# CI Prep 🚦

🔄 **[TMC-SYNC](../../../AGENTS.md):** read TMC every 5 minutes in a loop; joining mid-way → read the captain's plan, claim an `open:` job, start now; report each step to the captain, move only on its `GO`.

🛑 **Run it all, block nothing.** Every CI job's `make` target runs locally alongside the PR's CI. ❌ holding a push until it finishes: a found fix goes to the captain at once.

1. 🔴 `--failing` → `gh run view <id> --log-failed` for EVERY failed job; list every failure (test, file, line, error). Fix them all, not just the first
2. 📖 Re-read `.github/workflows/*.yml` and the `ci:` recipe in the [`Makefile`](../../../Makefile) every time. ❌ assume the steps
3. ⚡ **Fastest first, before any test:** `make lint` (setup, `[REPO-NO-ARTIFACTS]`, LFS pointers, `.claude` symlinks, `check-packages.py`, `check-links.py`, `test_scripts.py`, `scripts/ci/*.test.mjs`, every `osprey.toml` `--check --warnings-as-errors`, shellcheck, ruff, actionlint, pinned actions, deslop). A red here is fixed and sent at once
4. 🏃 Then the tests, shortest suite first or your assigned targets, each under `time`: `make test ONLY="<packages>"` (or `python3 scripts/test.py --compiler "$(scripts/osprey-compiler.sh)"`), `python3 scripts/gpt2.py --compiler "$(scripts/osprey-compiler.sh)"`, `make _qwen-pull-test _qwen-clients _coverage`, and `make _gpt2-parity`. A job over half its CI `timeout-minutes` is red: split it ([CI-PHASES])
5. 🔧 A red → run just that test (`make test ONLY="<name>"`), fix the root cause, rerun it, send the SHA at once; the suite keeps running. ❌ suppressions, skipped tests, dropped assertions, weaker gates, raised timeouts, reruns
6. 🪟 A platform this machine can't run (Linux on a Mac, macOS on Linux; note `ci.yml` runs `qwen` and records coverage on Linux while macOS tests Metal) → nearest equivalent, and read its CI log first
7. 📋 Post: "<check> PASS|FAIL <SHA> <minutes>"
8. 🤖 Pi: ALWAYS `zai/glm-5.4`. You launched it, you own its output: review every line and fix whatever it breaks
