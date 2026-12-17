---
trigger: glob
description: "Documentation"
globs: "docs/**, **/*.md"
paths:
  - "docs/**"
  - "**/*.md"
---

# Documentation

- Spec IDs are hierarchical slugs (`[GROUP-TOPIC]`), never numbers. Cite them in code and tests; on disagreement fix the stale side
- A plan holds only what is left. Finished → delete the item
- Every relative link resolves (`scripts/check-links.py`); link osprey's specs by full URL
- Every package README names the original project, its version, licence and authors, and lists each difference
- Root README in HTML tables, mermaid for diagrams, no ASCII art
