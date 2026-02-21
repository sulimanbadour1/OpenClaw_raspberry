# Configuration Guide

## Environment Variables

Supported keys:
- any variable matching `*_API_KEY`
- example: `PROVIDER_A_API_KEY`

Optional helper variable:
- `OPENCLAW_PROVIDER_KEY_MAP`
- format example: `google:PROVIDER_A_API_KEY,openrouter:PROVIDER_B_API_KEY`
- used by the monitor when provider-to-key naming is non-obvious

Use `.env` as source of truth locally, then apply:

```bash
./scripts/configure_env.sh --env-file .env --restart-gateway
```

## OpenClaw Paths

- `~/.openclaw/openclaw.json`: main runtime config
- `~/.openclaw/workspace/`: workspace prompt context
- `~/.openclaw/agents/main/agent/auth-profiles.json`: provider auth state
- `~/.openclaw/agents/main/sessions/`: session logs/locks

## Workspace Files

Install templates:

```bash
./scripts/install_workspace_templates.sh
```

Expected essentials:
- `WORKFLOW_AUTO.md`
- `MEMORY.md`
- `memory/YYYY-MM-DD.md`

## Service Env Template

Reference file:
- `templates/systemd/openclaw-gateway.service.d.env.conf.example`

Do not copy redacted placeholders directly into production without replacing values.
