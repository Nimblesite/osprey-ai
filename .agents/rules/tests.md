---
trigger: glob
description: "Suites and oracles"
globs: "**/tests/**, **/oracle/**, scripts/oracle/**"
paths:
  - "**/tests/**"
  - "**/oracle/**"
  - "scripts/oracle/**"
---

# Suites and oracles

- `tests/expected.py` is generated: change the case in `oracle/<name>.cpython`, then `make _oracle PACKAGE=<name> ORACLE_WITH="<package>==<version>"`. ❌ edit it by hand
- Integers, strings, shapes and token ids compare exactly. `+ - * / sqrt` floats at `rtol=1e-12` or tighter; values after `exp`, `ln` or `tanh` at `1e-9`. Looser needs its reason beside the case
- Seed every random case: regenerating must give the same bytes
- `expected_output.txt` changes only with the assertions. Run `make test ONLY="<name>"`: GC and ARC must match it, with zero live objects under ARC
- GPT-2 behaviour lives in `scripts/gpt2.py`, its tensors in `scripts/gpt2_oracle.py`, the Qwen server's clients in `qwen/server/tests`
