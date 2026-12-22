# Set up this repo in Claude's cloud

Do this once. Afterwards `osprey-ai` is in the environment list on your phone, the web and the desktop app.

1. Open https://claude.ai/settings/claude-code in a browser and find **Cloud environments**.
2. Click **Add**. **Name:** `osprey-ai`. **Repositories:** `Nimblesite/osprey-ai`.
3. **Network access:** choose **Full**.
4. **Setup script:** paste this:

```bash
#!/bin/bash
# Runs .devcontainer/setup.sh from the cloned repo.
{ find / -maxdepth 6 \( -path /proc -o -path /sys \) -prune -o -path '*/.devcontainer/setup.sh' -print0 2>/dev/null || true; } | xargs -0 -r -n1 bash
```

5. Click **Add environment**.

**Start working:** pick the osprey-ai repo and the `osprey-ai` environment, or open
https://claude.ai/code?repositories=Nimblesite/osprey-ai&environment=osprey-ai
