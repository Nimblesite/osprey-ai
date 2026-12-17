---
trigger: glob
description: "CI, scripts and make targets"
globs: ".github/**, Makefile, scripts/**"
paths:
  - ".github/**"
  - "Makefile"
  - "scripts/**"
---

# CI, scripts and make targets

- Three phases, each once: lint → tests with coverage → coverage gate. `CI` is the one required check and needs every job
- 🔐 Pin each action to a commit SHA with its version in a comment. Pull requests get `contents: read` only
- Pin tools in one place: the compiler (`scripts/osprey-version`), `osprey-pkg` (`scripts/osprey-pkg-version`), deslop (`scripts/install-deslop.sh`), clients (`scripts/qwen-clients.txt`), each download with its SHA-256
- CI never downloads the 18 GB Qwen weights. The 550 MB GPT-2 checkpoint is cached
- A gate is worth having only if it fails: each has a failing case in `scripts/test_scripts.py`
- Every target carries a `##` line for `make help`
