#!/usr/bin/env bash
# Lays the registry packages scripts/packages/osprey.lock pins (@osprey/testing and @osprey/jinja2) beside this
# repository's own in src/osprey/packages, where the suites' source roots name them. Both are gitignored. The released
# osprey-pkg fetches them and verifies each digest against the lock [REPO-SPLIT-DISTRIBUTION].
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
dest=$here/src/osprey/packages
lock=$here/scripts/packages/osprey.lock
stamp=$(cksum < "$lock")
[ "$(cat "$dest/.lock" 2>/dev/null)" = "$stamp" ] && exit 0
store=$here/target/packages
mkdir -p "$store"
cp "$here/scripts/packages/osprey.toml" "$lock" "$store/"
pkg=$("$here/scripts/osprey-pkg.sh")
(cd "$store" && { "$pkg" fetch || "$pkg" fetch; } && "$pkg" verify --offline) >&2
python3 - "$lock" <<'PY' | while read -r name digest; do
import json, sys
for package in json.load(open(sys.argv[1]))["packages"]:
    release = package["release"]
    print(release["package"]["name"].replace("-", "_"), release["digest"].split(":")[1])
PY
    rm -rf "${dest:?}/$name"
    cp -R "$store/.osprey/packages/@osprey/${name//_/-}/$digest" "$dest/$name"
done
echo "$stamp" > "$dest/.lock"
