#!/usr/bin/env bash
# [CI-LINT] Every check but the tests; any finding fails. Tools run at pinned versions through uvx, so a laptop and CI
# agree. Usage: scripts/lint.sh <compiler>
set -euo pipefail
cd "$(dirname "$0")/.."
compiler=${1:?usage: lint.sh <compiler>}
tool() { uvx --quiet --from "$1" "${@:2}"; }
tracked() { git ls-files -co --exclude-standard -- "$@"; }
# Arrays by a loop, not mapfile: macOS ships bash 3.2.
shell=() python=()
while IFS= read -r file; do shell+=("$file"); done < <(tracked '*.sh')
while IFS= read -r file; do python+=("$file"); done < <(tracked 'scripts/*.py')

echo "==> No build output, weights or registry copies in git [REPO-NO-ARTIFACTS]"
bad=$(git ls-files -ci --exclude-standard; tracked '*.wasm' '*.o' '*.a' '*.so' '*.dylib' '*.dll' '*.exe' '*.ll' '*.zip' '*.gz')
[ -z "$bad" ] || { echo "$bad"; exit 1; }
raw=$(git lfs fsck --pointers 2>&1) || { echo "$raw"; exit 1; }

echo "==> One copy of each skill and rule: .claude links to .agents"
for skill in .agents/skills/*/; do
  name=$(basename "$skill")
  [ -f ".claude/skills/$name/SKILL.md" ] && [ -L ".claude/skills/$name" ] || { echo ".claude/skills/$name must link to ../../.agents/skills/$name"; exit 1; }
done
[ -L .claude/rules ] || { echo ".claude/rules must link to ../.agents/rules"; exit 1; }

echo "==> Packages: licences, notices, sources, oracles, exports"
python3 scripts/check-packages.py
python3 scripts/check-links.py
(cd scripts && python3 -m unittest -q test_scripts)
node --test scripts/ci/*.test.mjs > /dev/null || { node --test scripts/ci/*.test.mjs; exit 1; }

echo "==> Every Osprey project, warnings as errors"
tracked '*osprey.toml' ':!scripts/packages' | xargs -n1 dirname | xargs -P4 -I{} "$compiler" {} --check --quiet --warnings-as-errors

echo "==> Shell, Python, workflows"
tool shellcheck-py==0.12.0.1 shellcheck "${shell[@]}"
tool ruff==0.17.7 ruff check "${python[@]}"
tool ruff==0.17.7 ruff format --check "${python[@]}"
tool actionlint-py==1.7.12.24 actionlint
unpinned=$(grep -rnE 'uses: [^./]' .github | grep -vE '@[0-9a-f]{40} # ' || true)
[ -z "$unpinned" ] || { echo "pin each action to a commit SHA with its version in a comment:"; echo "$unpinned"; exit 1; }

echo "==> Duplication (.deslop.toml)"
[ "$(target/bin/deslop --version 2>/dev/null)" = "deslop $(sed -n 's/^version=//p' scripts/install-deslop.sh)" ] || scripts/install-deslop.sh target/bin
target/bin/deslop . --nohtml --nojson --output target/deslop-report --log-to-console --log-level error --no-color
