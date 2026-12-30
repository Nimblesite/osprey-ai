---
name: verify-release
description: After an osprey-ai release, tests the PUBLISHED source archive and PUBLISHED @osprey registry packages in clean directories, then every open issue the release may have fixed, logs the evidence on each issue, and closes only the ones that pass. Use after a release goes live, or when the user says "verify the release", "close fixed issues", or "check tickets against the release".
---

# Verify Release ✅

Issues close only on evidence from the **published** release archive and **published** registry packages. A working tree or a local build proves nothing: its evidence is void and the issue stays open.

## 1. Fetch the release

```sh
V=$(gh release view --json tagName -q .tagName)
tmp=$(mktemp -d)
curl -fsSL "https://github.com/Nimblesite/osprey-ai/archive/refs/tags/$V.tar.gz" | tar -xz -C "$tmp"
git clone --depth 1 --branch "$V" https://github.com/Nimblesite/osprey-ai.git "$tmp/repo"
find "$tmp/repo/.git/hooks" -maxdepth 1 -type f ! -name '*.sample' -delete
```

**Prove what you're testing:** `git fetch --tags && git rev-parse "$V^{commit}"` matches `git -C "$tmp/repo" rev-parse HEAD` and the reviewed `main` commit, the release tarball unpacked cleanly into `$tmp`, and `gh release view "$V"` shows the page and no attached build output ([REPO-NO-ARTIFACTS]). On a mismatch, 🛑 stop and report.

## 2. Test the release and published packages

- In `$tmp/repo` (a clean checkout of tag `$V` with Git LFS objects; `make setup` and `make lint` use `git lfs pull` and `git ls-files`, which do not run in the `.git`-less tarball): `make setup && make lint && make test` on the released compiler in its `scripts/osprey-version` (on macOS, note `ci.yml` skips `qwen` on macOS runners due to `osprey#665`; confirm Linux CI passed `qwen` and coverage on the tagged commit). Every suite passes under GC and ARC with zero live ARC objects, and coverage meets `scripts/coverage-thresholds.json`.
- For every `@osprey/<name>` package published in this release: resolve `pkg_bin=$("$tmp/repo/scripts/osprey-pkg.sh")` and `compiler=$("$tmp/repo/scripts/osprey-compiler.sh")`, then in a fresh empty directory run `"$pkg_bin" add @osprey/<name>` and run its README example with `"$compiler"`. Confirm `https://packages-api.ospreylang.dev/v1/packages/@osprey/<name>` serves the new live release.

## 3. Collect candidates

Open issues touched since the previous tag: those referenced in PRs or commits between the two tags (`git log <prev>..$V`, `gh pr list --state merged --search "merged:>=<prev-date>"`), plus any open issue whose area the diff touched. Skip nothing because it looks unrelated.

## 4. Test each issue against the release

- Reproduce with the issue's own steps and acceptance criteria, exactly, in the extracted archive or against the published `@osprey/<name>` package.
- Run the pinning test named in the fix PR, and confirm it exists on the tag (`git show $V:<path>`). No pinning test means the fix isn't verified: write one, land it through `/release`, and leave the issue open.
- Repeat with permutations: the original input plus variants (other inputs, edge sizes, platforms) where the issue allows.

## 5. Log evidence on the issue (always, pass or fail)

`gh issue comment <n> --body-file <file>`, holding:
- **Version tested:** the tag, its commit, the published package release (`eX.rY`), the compiler version and the OS
- **Steps and inputs:** the exact commands and what they ran on
- **Observed:** the actual output, not "works"
- **Verdict:** ✅ fixed in X.Y.Z / 🔴 still reproduces in X.Y.Z

## 6. Close or keep

- ✅ Close only when every step passed on the release: `gh issue close <n> --reason completed`.
- 🔴 Keep it open, add the `regression` label (`gh label create regression` if missing) if it was said to be fixed, and feed it into the next `/release` loop.
- ❌ Closing via PR keywords, without a version-stamped evidence comment, or on a local build's result.
- 🧹 **Then clear the plans:** delete each `- [x]` item this release verified from `docs/plans/`, and a plan whose last item went. An item that failed here is unticked, not deleted.

Pi agents may run repros; their evidence counts only after you rerun it yourself on the archive and published packages.

Remove `$tmp`, then report: tag, commit, release URL, published packages verified, check counts, issues closed, issues still open with the reason.
