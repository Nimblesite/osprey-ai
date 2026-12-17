---
name: port-package
description: "Ports a CPython package, or more of one, to Osprey's Python flavor with the real package as the oracle. Use when the user says 'port', 'add a package', 'support X from numpy', or asks for a missing API."
---

# Port a package 🧩

Contract: [python-ports](../../../docs/specs/python-ports.md).

1. 📜 **Licence first.** Read the original's licence. Will you adapt its code or data, or only its API? Record it in `license-audit.json`, `NOTICE.md` and `LICENSES/` as you go
2. 📌 Pin the version. List the upstream test families for each API you support ([PORT-UPSTREAM-TEST-PARITY])
3. 🔬 Write `oracle/<name>.cpython` first: each case computed by the real package. Run `make _oracle PACKAGE=<name> ORACLE_WITH="<package>==<version>"`
4. 🔴 Write `tests/main.py` against `expected.py` and see it fail
5. ✍️ Port in `src/`, upstream's names, argument order and logic. Read [the rules](../../rules/python-flavor.md)
6. 🟢 `make test ONLY="<name>"` under GC and ARC, then read the output and save it as `expected_output.txt`
7. ⬆️ Add the coverage floor (at least 90), the README with every difference, and the [catalog](../../../docs/specs/python-ports.md) row
8. 🚦 `make lint`, then commit
