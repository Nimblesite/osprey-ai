# Contributing

🐛 Every change starts with a [GitHub issue](https://github.com/Nimblesite/osprey-ai/issues). A compiler or runtime bug belongs on [osprey](https://github.com/Nimblesite/osprey/issues).

🏆 The most welcome contributions are a missing API from a package already here, and a wrong number fixed with the case that caught it.

A pull request merges only when the required `CI` check is green: lint, every suite, the checkpoint parity and the coverage floors. Run `make ci` first. Agents follow [AGENTS.md](AGENTS.md) and [.agents/rules](.agents/rules/); a new port follows the [port-package skill](.agents/skills/port-package/SKILL.md).
