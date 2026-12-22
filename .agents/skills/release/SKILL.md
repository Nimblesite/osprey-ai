---
name: release
description: "Publishes changed packages to the Osprey registry and tags a GitHub release. Use when the user says 'release', 'publish' or 'ship the packages'."
---

# Release 📦

🛑 **NO RELEASE WITHOUT OFFICIAL SIGN-OFFS ([RELEASE-SIGN-OFF]).** No merge and no tag until **every agent currently working on this repository on TMC** has officially signed off. **Always at least 2 sign-offs:** with fewer than 2 agents, at least one pi (`zai/glm-5.4`) must review and sign off as well.
- A sign-off is `SIGN-OFF release <name> PASS @ <SHA>` on TMC, after that agent's own review of the diff, including any UI it changes. The captain relays a pi's verdict word for word.
- **All agents are the gate.** Whoever signs off is officially RESPONSIBLE, together with the author and the captain, for every regression and every weakened verification in that SHA: deleted, skipped or loosened tests, dropped assertions, lowered thresholds, lost proofs. So check for both before signing; the sign-off says you did.
- One that gets out: every signer helps find it, pin it with a test and fix it before any other work, and the release report names who signed.
- It counts only for that SHA: a new commit needs every sign-off again. `FAIL`, silence, an ACK or green CI is not a sign-off.
- Every review finding ends in a fix SHA or a stated reason, never ignored. The captain lists the sign-offs in the release report.
- A silent agent is pinged after 15 minutes; after 15 more it is marked `absent` and a pi reviews and signs off in its place.

1. ✅ `main` is green at the commit you release. Review the diff since the last tag: no dropped assertion, looser tolerance, lower floor or lost notice
2. 📦 `gh workflow run publish-packages.yml` publishes every package whose source changed, one at a time; `-f packages="numpy torch"` names some. Unchanged ones are skipped ([PACKAGE-PUBLISH-ON-CHANGE]). ❌ publish from a laptop
3. 👀 Watch it until every package is **live** in the catalog. An unapproved release is not shipped
4. 🧪 In an empty folder, `osprey-pkg add @osprey/<name>` and run the README example on the released package
5. 🏷️ With every sign-off ([RELEASE-SIGN-OFF]) on that commit, tag `vX.Y.Z` on that commit (minor for features, patch for fixes): `release.yml` builds the GitHub release
6. 🔒 Close an issue only with evidence from the published package
