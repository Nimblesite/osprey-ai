---
name: submit-pr
description: "Opens a pull request after CI passes locally and watches it to green. Use when the user asks to submit, create or open a PR."
---

# Submit a PR 🚀

1. 🚦 `/ci-prep` first. ❌ a PR with red steps, or from `main`
2. 📝 Title = the change. Body = what, why, how tested, spec IDs. ❌ closing keywords: an issue closes once the published package passes
3. 👀 `gh pr checks --watch`. Red → fix the cause, ❌ rerun a flake
