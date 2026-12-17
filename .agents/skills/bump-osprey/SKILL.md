---
name: bump-osprey
description: "Moves this repository to a newer released Osprey compiler or osprey-pkg and fixes what changed. Use when the user says 'bump osprey', 'update the compiler', or a new Osprey release is out."
---

# Bump Osprey ⬆️

1. 🏷️ `gh release view --repo Nimblesite/osprey`; read the notes for breaking changes
2. 📌 Set `scripts/osprey-version` and replace the digests in `scripts/osprey-version.sha256` with the release's own `.sha256` values. The same for `osprey-pkg-version` from `Nimblesite/osprey-packages`
3. 🧪 `make ci`. Red = a language change (fix the port) or a compiler bug (file it on `Nimblesite/osprey` with a small repro, and stay on the old version)
4. ❌ never change `expected.py`, a golden or a tolerance to suit the new compiler
5. 📋 Report the versions, what broke, what you fixed and any issue filed
