---
name: code-dedup
description: "Finds duplicated and dead code with deslop, then merges or deletes the worst. Use when the user says 'deduplicate', 'find duplicates', 'remove dead code' or 'DRY up'."
---

# Code dedup 🧹

1. 🔎 `deslop top-offenders` and `find-similar` ([docs](https://deslop.live/docs/for-ai/))
2. ⚖️ Merge real duplication. Leave two ports that mirror two different upstreams
3. 🗑️ Delete dead code, unused exports and stale comments now
4. ⬇️ Lower `max_duplication_percent` in `.deslop.toml` to the new figure
5. 🟢 `make test` stays green
