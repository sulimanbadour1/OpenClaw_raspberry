# OpenClaw + Ollama on Raspberry Pi 5 - Setup Guide

## Quick Start (after a reboot or fresh boot)

Everything auto-starts on boot. You don't need to do anything.
Just open Telegram and message `@sul_pi5_bot`.

If something isn't working, here's how to check and start manually:

```bash
# 1. Check if everything is running
openclaw health
openclaw channels status

# 2. If Ollama is not running
sudo systemctl start ollama

# 3. If the OpenClaw gateway is not running
systemctl --user start openclaw-gateway

# 4. If Telegram says "not running"
systemctl --user restart openclaw-gateway
```

## How to Open and Use the AI

### Option A: Telegram (recommended, use from anywhere)
1. Open **Telegram** on your phone or computer
2. Search for `@sul_pi5_bot`
3. Send any message - it replies in ~5 seconds
4. You can ask it anything, tell it to run commands on the Pi, etc.

### Option B: Terminal on the Pi
```bash
openclaw agent --session-id chat --message "Hello, what can you do?"
```

### Option C: Interactive Chat (TUI)
```bash
openclaw tui
```
Press `Ctrl+C` to exit.

### Option D: Web Browser
```bash
openclaw dashboard
```
Opens at `http://localhost:18789`.

### Option E: Talk to Ollama directly (offline, no internet needed)
```bash
ollama run qwen2.5:3b
```
~5.8 tok/s, works fully offline. Type `/bye` to exit.

## Overview

This Pi 5 runs OpenClaw as a personal AI agent, accessible via Telegram.
It uses Google Gemini 2.5 Flash (free tier) as the primary model, with
5 fallback models across 4 providers to handle API rate limits, and a
local Ollama model as the final offline backup.

## Architecture

```
Telegram (@sul_pi5_bot)
    |
OpenClaw Gateway (ws://127.0.0.1:18789)
    | (tries each in order until one works)
1. Google Gemini 2.5 Flash     (primary, cloud, free)
2. Google Gemini 2.5 Flash Lite (fallback, cloud, free)
3. Groq Llama 3.3 70B          (fallback, cloud, free, very fast)
4. Cerebras Qwen 3 235B        (fallback, cloud, free, very fast)
5. OpenRouter auto-router      (fallback, cloud, free models)
6. OpenRouter GPT-OSS 120B     (fallback, cloud, free)
7. Ollama qwen2.5:3b           (last resort, local, offline)
```

## Model Fallback Chain

| # | Model | Provider | Speed | Free Tier Limits |
|---|-------|----------|-------|------------------|
| 1 | Gemini 2.5 Flash | Google | Fast | 10 RPM, 250 req/day, 250K tok/min |
| 2 | Gemini 2.5 Flash Lite | Google | Fast | 15 RPM, 1000 req/day |
| 3 | Llama 3.3 70B | Groq | Very fast | 30 RPM, ~1000 req/day |
| 4 | Qwen 3 235B | Cerebras | Very fast | 30 RPM, 1M tok/day |
| 5 | Auto-router (free) | OpenRouter | Varies | 50 req/day |
| 6 | GPT-OSS 120B | OpenRouter | Fast | 50 req/day |
| 7 | Qwen 2.5 3B | Ollama (local) | ~5.8 tok/s | Unlimited, offline |

Combined daily capacity: ~2,300+ cloud requests before hitting the local model.

### Rate Limit Refresh Schedule
- **Per-minute limits (RPM, TPM)**: Reset every 60 seconds
- **Per-day limits (RPD)**: Reset at midnight UTC
- When a model hits its limit, OpenClaw automatically tries the next one

## Services

### Ollama (system service)
- **Service**: `ollama.service` (systemd system)
- **Port**: 11434 (bound to 0.0.0.0)
- **Model**: qwen2.5:3b (local, 1.9GB)
- **Config**: `/etc/systemd/system/ollama.service`
- **Key settings**:
  - `OLLAMA_KEEP_ALIVE=-1` (model stays loaded forever)
  - `OLLAMA_FLASH_ATTENTION=true` (faster inference)
  - `OLLAMA_LOAD_TIMEOUT=30m` (generous load timeout)
  - `OLLAMA_CONTEXT_LENGTH=4096` (limits memory usage)
  - `OLLAMA_NUM_PARALLEL=1` (prevents CPU overload)

```bash
sudo systemctl status ollama
sudo systemctl restart ollama
ollama list                    # show downloaded models
ollama run qwen2.5:3b         # test locally
```

### OpenClaw Gateway (user service)
- **Service**: `openclaw-gateway.service` (systemd user)
- **Port**: 18789 (loopback)
- **Config**: `~/.openclaw/openclaw.json`
- **Auth profiles**: `~/.openclaw/agents/main/agent/auth-profiles.json`
- **Workspace**: `~/.openclaw/workspace/`
- **Sessions**: `~/.openclaw/agents/main/sessions/`
- **Env override**: `~/.config/systemd/user/openclaw-gateway.service.d/env.conf`

```bash
systemctl --user status openclaw-gateway
systemctl --user restart openclaw-gateway
openclaw health                # check gateway health
openclaw channels status       # check Telegram status
openclaw models list           # check model config
```

## API Keys and Providers

All providers use free tiers. No credit card required.

| Provider | API Key Env Var | Console URL |
|----------|----------------|-------------|
| Google Gemini | `GEMINI_API_KEY` | https://aistudio.google.com/apikey |
| Groq | `GROQ_API_KEY` | https://console.groq.com/keys |
| Cerebras | `CEREBRAS_API_KEY` | https://cloud.cerebras.ai |
| OpenRouter | `OPENROUTER_API_KEY` | https://openrouter.ai/settings/keys |
| Ollama | `OLLAMA_API_KEY` | Local (no signup needed) |

API keys are stored in three places:
1. `~/.bashrc` - for CLI usage
2. `~/.config/systemd/user/openclaw-gateway.service.d/env.conf` - for the gateway service
3. `~/.openclaw/agents/main/agent/auth-profiles.json` - for the embedded agent

### Rotating or adding API keys
```bash
# Add a new API key via CLI
openclaw models auth paste-token --provider groq
# Then paste your key when prompted

# Or edit the env.conf file directly
nano ~/.config/systemd/user/openclaw-gateway.service.d/env.conf
systemctl --user daemon-reload
systemctl --user restart openclaw-gateway
```

## Telegram Bot

- **Bot**: @sul_pi5_bot
- **DM policy**: pairing (first message requires approval)
- **Stream mode**: partial (streams responses as they generate)

### First-time pairing
1. Open Telegram and find @sul_pi5_bot
2. Send any message (e.g. "hello")
3. The bot will ask you to pair. Run on the Pi:
   ```bash
   openclaw pairing list --channel telegram
   openclaw pairing approve --channel telegram <code>
   ```
4. After approval, the bot responds to your messages

## File Locations

| File | Purpose |
|------|---------|
| `/etc/systemd/system/ollama.service` | Ollama system service |
| `~/.config/systemd/user/openclaw-gateway.service` | Gateway user service |
| `~/.config/systemd/user/openclaw-gateway.service.d/env.conf` | API keys for gateway |
| `~/.openclaw/openclaw.json` | Main OpenClaw config (models, channels, gateway) |
| `~/.openclaw/workspace/` | Agent workspace (AGENTS.md, SOUL.md, USER.md) |
| `~/.openclaw/agents/main/agent/auth-profiles.json` | Model auth tokens |
| `~/.openclaw/agents/main/sessions/` | Chat session history |
| `~/.openclaw/devices/paired.json` | Device pairing table |
| `~/.openclaw/identity/` | CLI device identity |
| `~/.bashrc` | Shell env vars (all API keys) |
| `~/Desktop/SETUP.md` | This file |

## Troubleshooting

### Gateway "pairing required" error
The device scopes in `~/.openclaw/devices/paired.json` must include:
`operator.read`, `operator.admin`, `operator.approvals`, `operator.pairing`

### Ollama stuck / high CPU
```bash
sudo systemctl restart ollama   # kills stuck runners
```

### Stale session locks
```bash
rm -f ~/.openclaw/agents/main/sessions/*.lock
rm -f ~/.openclaw/agents/main/sessions/*.jsonl
systemctl --user restart openclaw-gateway
```

### Context overflow errors
The workspace files in `~/.openclaw/workspace/` should be kept small (~1KB total).
Large workspace files cause context overflow on models with low token limits
(e.g. Groq free tier: 12K TPM).

### "does not support tools" error
Some Ollama models (e.g. gemma3) don't support tool calling. Use models that do:
- `qwen2.5:3b` (current, works)
- `llama3.2:3b` (alternative)

### API rate limit reached
OpenClaw automatically falls through the fallback chain. If all cloud models are
rate-limited, it uses the local Ollama model. Rate limits reset:
- Per-minute limits: every 60 seconds
- Per-day limits: at midnight UTC

### Check logs
```bash
openclaw doctor                          # full health check
journalctl -u ollama -f                  # ollama logs
journalctl --user -u openclaw-gateway -f # gateway logs
tail -f /tmp/openclaw/openclaw-*.log     # gateway detailed logs
```

### System overload (Pi 5 has 4 cores, 8GB RAM)
If load average > 4, kill heavy processes:
```bash
uptime                       # check load
sudo kill -9 $(pgrep -f "ollama runner")  # kill stuck inference
pkill -f "openclaw-agent"    # kill stuck agent
```

## Advanced Usage

### Switching Models
```bash
# Change the default model
openclaw models set google/gemini-2.5-flash       # cloud (fast, free)
openclaw models set groq/llama-3.3-70b-versatile   # cloud (very fast, free)
openclaw models set ollama/qwen2.5:3b              # local (slow, offline)

# See current model and fallbacks
openclaw models list

# Pull a new local model (must support tool calling)
ollama pull llama3.2:3b     # 3B params, supports tools
ollama pull qwen2.5:7b     # 7B params, better quality but needs more RAM
```

### Using Ollama from Other Devices
Ollama is accessible at `http://<pi-ip>:11434` from any device on your
network. Find the Pi's IP with `hostname -I`.

```bash
# API call from another device
curl http://<pi-ip>:11434/api/generate \
  -d '{"model":"qwen2.5:3b","prompt":"Hello","stream":false}'
```

Compatible apps:
- **Open WebUI** - web chat interface
- **Enchanted** - macOS/iOS native app
- **Continue.dev** - VS Code AI extension
- Any app supporting the OpenAI-compatible API at `/v1/chat/completions`

### Starting and Stopping Everything
```bash
# Start everything (both auto-start on boot)
sudo systemctl start ollama
systemctl --user start openclaw-gateway

# Stop everything
systemctl --user stop openclaw-gateway
sudo systemctl stop ollama

# Restart (fixes most issues)
sudo systemctl restart ollama
systemctl --user restart openclaw-gateway

# Check status
openclaw health
openclaw channels status
```

## Disabled Services

- `openclaw-gateway-pi5.service` - old pi5 profile gateway (disabled, was conflicting)

## Updating

```bash
pnpm update -g openclaw        # update OpenClaw
curl -fsSL https://ollama.com/install.sh | sh  # update Ollama
```
