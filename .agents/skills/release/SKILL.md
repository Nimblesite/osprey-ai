---
name: release
description: "Publishes changed packages to the Osprey registry and tags a GitHub release. Use when the user says 'release', 'publish' or 'ship the packages'."
---

# Release 📦

1. ✅ `main` is green at the commit you release. Review the diff since the last tag: no dropped assertion, looser tolerance, lower floor or lost notice
2. 📦 `gh workflow run publish-packages.yml` publishes every package whose source changed, one at a time; `-f packages="numpy torch"` names some. Unchanged ones are skipped ([PACKAGE-PUBLISH-ON-CHANGE]). ❌ publish from a laptop
3. 👀 Watch it until every package is **live** in the catalog. An unapproved release is not shipped
4. 🧪 In an empty folder, `osprey-pkg add @osprey/<name>` and run the README example on the released package
5. 🏷️ Tag `vX.Y.Z` on that commit (minor for features, patch for fixes): `release.yml` builds the GitHub release
6. 🔒 Close an issue only with evidence from the published package
