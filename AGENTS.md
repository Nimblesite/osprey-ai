# AGENTS.md 🧠

**Osprey AI:** Osprey ports of 16 AI and scientific Python packages (`numpy`, `torch`, `transformers`, `pydantic_ai`…), GPT-2 and Qwen3.8 running on them, and three small application ports. It moved out of [osprey](https://github.com/Nimblesite/osprey), which keeps the language, the GPU runtime and the general packages.

## 🎯 What this repository promises
- 🔬 **Same numbers as the real package.** Every expected value is computed by the real CPython package ([PORT-TEST-ORACLE]). ❌ copying a port's own output into `expected.py`; ❌ a looser tolerance to pass
- 🧩 **Public API identical to the original**, logic as close as possible; each README lists every difference
- 📜 **Licences to the letter and beyond.** Keep every notice; credit and link the original repo; record retained material in `src/osprey/packages/license-audit.json` ([PACKAGE-LICENSES]). `scripts/check-packages.py` enforces it
- 🖥️ **One body for CPU and GPU**: the installed handler or `OSPREY_GPU` decides where arithmetic runs ([PORT-DEVICE]). A device claim needs a run with completed dispatches; a host run proves nothing about it

## 🏗️ Workspace
- 📍 Builds from this checkout alone, with **released Osprey only**: the compiler at `scripts/osprey-version`, `@osprey/testing` and `@osprey/jinja2` from the registry (`scripts/packages/osprey.lock`), both laid into gitignored folders. ❌ read, clone or copy an osprey checkout. Need a newer compiler → bump `scripts/osprey-version` to a released tag
- 🎯 `make help` first. `make setup`, `make lint`, `make test` (`ONLY="numpy"` while working), `make ci`
- 🐛 A compiler or runtime bug → file it on [osprey](https://github.com/Nimblesite/osprey/issues) with a repro. ❌ work around it silently here
- 🧾 Specs and plans: `docs/`. Cite IDs (`[PORT-SUITE]`). Language, runtime and GPU specs stay in osprey
- 🚫📦 **No build output in git**: binaries, weights, reports, registry copies ([REPO-NO-ARTIFACTS]). Media and tensor fixtures go in Git LFS (`.gitattributes`)

## 🔒 Safety
- 1️⃣ Memory safety and security first, 0️⃣ tolerance
- 🛑 Osprey never panics, aborts or exits: every failure is `Result` or a handled effect ([FAILURE-EXPLICIT]). ❌ fake zero or empty values
- 🟥 Any compiler warning fails CI. ❌ silence one

## 🧪 Tests
- ✅ Many inputs, many assertions, end to end. Test before fix. ❌ weaken, skip or delete a test
- ⬆️ `scripts/coverage-thresholds.json` only goes up
- 🚦 CI = lint → tests with coverage → coverage gate, then one required `CI` check. ❌ weaken a gate or timeout

## ✍️ Code
- 🐛 Duplication and dead code are bugs: run [deslop](https://deslop.live/docs/for-ai/). Files < 500 LOC, functions < 20 LOC, pure functions, immutable types
- 🧹 Drop every type annotation the compiler can infer
- 📦 Minimize dependencies

## 🤝 Workflow
- 🏷️ TMC names = repo + harness + number (`OspreyAIClaude1`)
- 🚧 **All agents are the gate ([RELEASE-SIGN-OFF]).** Every agent is officially RESPONSIBLE for regressions and for any weakening of verification, whoever wrote them. Nothing merges for a release or gets tagged without every agent's sign-off on that exact commit, never fewer than 2 ([release skill](.agents/skills/release/SKILL.md))
- 🚢 **One pusher:** only the holder of the TMC lock `captain:osprey-ai` pushes (`/submit-pr`); everyone else commits locally and sends it the SHA. ❌ subagents, linked worktrees, git hooks
- 🔄 **[TMC-SYNC]:** read TMC every turn and at least every 5 minutes (a loop, also while waiting on CI). Your `plan` says `<skill> <step>: <what> @ <SHA>`; on finishing a step send the captain `STEP <skill>/<step> <name> PASS|FAIL|DONE @ <SHA>`. The captain's plan is the process state (`current_task` = `<step> | open: <jobs> | next: <step>`); joining mid-way → claim an `open:` job and start. Only the captain moves the group on with `GO <skill>/<step> @ <SHA>`
- 🤖 Legwork → pi: ALWAYS `zai/glm-5.4`. You launched it, you own its output: fix whatever it breaks
- 📦 Packages publish only through `publish-packages.yml` from `main` ([PORT-PUBLISH]); ❌ from a laptop
- 🙅 Never commit as co-author
- 📈 Leave it better: more coverage, less code, faster CI, docs that match the code
- 🗂️ Git LFS without hooks: after `git push`, run `git lfs push origin <branch>`; CI fails a missing object
