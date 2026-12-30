---
name: release-review
description: Hostile review of the current branch (or main HEAD) against the last osprey-ai release tag, hunting regressions, memory-safety holes, weakened tests, oracles and gates, and breaking each change by attack. Files each confirmed released bug as a GitHub issue. Use when the user says "release review", "adversarial review", "regression review", "review against the release", and at every step of a release.
---

🚨 **[INVARIANT: WHAT MAKES A PROOF REAL](https://github.com/Nimblesite/osprey/blob/main/docs/specs/tooling/ProofGuard.md#-invariant-what-makes-a-proof-real-)** 🚨

# Release Review 🕵️

🔄 **[TMC-SYNC](../../../AGENTS.md):** read TMC every 5 minutes in a loop; joining mid-way → read the captain's plan, claim an `open:` job, start now; report each step to the captain, move only on its `GO`.

Assume the release is broken and prove where. A clean verdict needs evidence for every file, not an absence of findings.

1. 📊 `git fetch --tags && git diff <last tag>...HEAD --stat`. Read **every** changed file beside its old version (`git show <tag>:<path>`), riskiest first: `.github/workflows/*.yml`, `scripts/lint.sh`, `scripts/test.py`, `scripts/coverage.py`, `scripts/check-packages.py`, `scripts/ci/*`, `Makefile`, `src/osprey/packages/*` (sources, oracles, `license-audit.json`), `src/osprey/examples/llms/*`, then READMEs and docs. ❌ sampling; generated `tests/expected.py` is checked against its `oracle/<name>.cpython`
2. 🔒 Memory safety first: GC vs ARC parity, zero live ARC objects (`[osp-arc] exit: 0 live objects`), untrusted HTTP, JSON, tokenizer, safetensors and GGUF input (`pydantic_ai`, `qwen/server`, `tokenizers`, `safetensors`, `gguf`), integer overflow
3. 🚨 Every removed guard, error path, default, `Result` or effect handler is guilty until proven safe. Osprey never panics ([FAILURE-EXPLICIT]); different output under GC and ARC, or host and GPU ([PORT-DEVICE]), is a finding
4. 🧪 Weakened proof is a regression: deleted or skipped tests (`--diff-filter=D`), dropped assertions or permutations, copied port output into `expected.py` or loosened tolerances ([PORT-TEST-ORACLE]), lowered `scripts/coverage-thresholds.json`, raised `.deslop.toml`, lost licences, notices or credits in `NOTICE.md` or `license-audit.json` ([PACKAGE-LICENSES]), new `if:` skips, raised timeouts, lint suppressions (`shellcheck disable`, `noqa`)
5. 🔦 **Look for what no check sees, not only what changed:** every tracked `.py`/`.osp` project compiles with `--warnings-as-errors`, README commands run on the pinned compiler, assertion counts match `expected_output.txt`, and device claims have completed-dispatch evidence ([PORT-DEVICE]). An error there that CI passed is a finding against CI
6. ⚔️ **Attack every behaviour change:** write a failing test or repro (empty, huge, unicode, NaN/Inf, concurrent, malformed, off-by-one; for gates and scripts: failing cases in `scripts/test_scripts.py` or `scripts/ci/*.test.mjs`) and run it. ❌ full CI
7. 🔌 Wiring: Makefile target → CI job → required `CI` check, read from the CI log and not the YAML; `release.yml` and `publish-packages.yml` checks; zero git hooks
8. ✅ Confirm each finding: input → wrong output, with the command. Unproven → keep attacking or drop it
9. 📋 Bug in the released tag → `gh issue list --search` for duplicates, then `gh issue create --label bug`; a compiler or runtime bug goes to `Nimblesite/osprey` with a repro. Branch-only bug → failing test, fixed or sent to its owner on TMC. Report severity first with repros, plus the full file list reviewed. Any confirmed regression blocks the release
10. 🤖 Pi: ALWAYS `zai/glm-5.4`, one bounded file set each. You launched it, you own its output: confirm every claim yourself
