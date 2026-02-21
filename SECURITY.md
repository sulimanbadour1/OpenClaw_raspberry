# Security Notes

## Secrets Handling
- Do not commit API keys, tokens, or service credentials.
- Store secrets in environment variables or local files excluded by `.gitignore`.
- Use `.env.example` as a template only.

## Sensitive Local Paths (Do Not Commit)
- `~/.bashrc`
- `~/.openclaw/agents/main/agent/auth-profiles.json`
- `~/.config/systemd/user/openclaw-gateway.service.d/env.conf`

## Before Pushing
Run:

```bash
git status
rg -n "(sk-[A-Za-z0-9]|API_KEY\\s*=|Bearer\\s+[A-Za-z0-9_-]{20,})" .
```

Then confirm no real key values are present in tracked files.
