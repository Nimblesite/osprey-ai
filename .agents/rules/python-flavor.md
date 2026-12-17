---
trigger: glob
description: "Writing a port"
globs: "src/osprey/**/*.py, src/osprey/**/*.osp"
paths:
  - "src/osprey/**/*.py"
  - "src/osprey/**/*.osp"
---

# Writing a port

- Every `.py` under `src/osprey` is **Osprey**, not CPython, and starts with `# osprey: flavor=python`. CPython scripts there end in `.cpython`. Exceptions: `gpt2/reference.py`, and the CPython tools in `qwen/eval`, `qwen/speed` and `qwen/pull_test_server.py`
- Keep the original's names and argument order. Where Osprey cannot spell it, note the difference in the README
- A failure is a `Result`. Library integer arithmetic raises `Arith`; the caller wraps it in `attempt(lambda: ...)`
- Export only what the suite tests: every `__all__` name must appear in `tests/`
- Ported code or data from upstream? Add its notice to `LICENSES/`, credit it in `NOTICE.md`, record it in `license-audit.json` with its SHA-256, in the same commit
- Learn the language: [Python flavor for AI](https://www.ospreylang.dev/docs/python/for-ai/) · [flavors](https://www.ospreylang.dev/docs/flavors/) · [spec](https://www.ospreylang.dev/spec/)
