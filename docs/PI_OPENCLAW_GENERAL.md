# OpenClaw + Ollama on Raspberry Pi 5 (General, Sanitized)

This is a generic deployment guide with no personal identifiers, no real API keys, and no device-specific bot/account names.

## Scope
- Target: Raspberry Pi 5 (8GB recommended)
- Runtime: OpenClaw gateway + Ollama local models
- Access: terminal, browser UI, optional messaging channel

## Quick Start

```bash
# Health checks
openclaw health
openclaw channels status

# Start services if needed
sudo systemctl start ollama
systemctl --user start openclaw-gateway
```

## Basic Usage

```bash
# Single message in terminal
openclaw agent --session-id chat --message "Hello"

# TUI mode
openclaw tui

# Dashboard
openclaw dashboard   # usually http://localhost:18789

# Direct local LLM test
ollama run qwen2.5:3b
```

## Generic Architecture

```text
Messaging Channel (optional)
    |
OpenClaw Gateway (loopback websocket/http)
    |
Primary cloud model(s)
Fallback cloud model(s)
    |
Local Ollama model (final offline fallback)
```

## Services

### Ollama (system service)
- Service: `ollama.service`
- Typical port: `11434`
- Recommended: keep one small model preloaded for fast fallback

```bash
sudo systemctl status ollama
sudo systemctl restart ollama
ollama list
```

### OpenClaw Gateway (user service)
- Service: `openclaw-gateway.service`
- Typical local port: `18789`
- Main config: `~/.openclaw/openclaw.json`

```bash
systemctl --user status openclaw-gateway
systemctl --user restart openclaw-gateway
openclaw models list
```

## Secrets and Identity (Sanitized)

Never commit real secrets. Use placeholders and local-only files.

- `PROVIDER_A_API_KEY=<redacted>`
- `PROVIDER_B_API_KEY=<redacted>`
- `PROVIDER_C_API_KEY=<redacted>`

Recommended storage:
1. Shell environment (`~/.bashrc` or `~/.profile`)
2. User service override (`~/.config/systemd/user/openclaw-gateway.service.d/env.conf`)
3. OpenClaw auth profiles (local runtime files only)

## Local LLMs That Can Run on Pi 5

Important: exact performance depends on quantization, context size, and concurrent load.

### Best fit (fastest and most stable on Pi 5)
- `qwen2.5:0.5b`
- `qwen2.5:1.5b`
- `qwen2.5:3b`
- `llama3.2:1b`
- `llama3.2:3b`
- `tinyllama:1.1b`
- `smollm2:135m`
- `smollm2:360m`
- `smollm2:1.7b`
- `phi3:mini`

### Usable but heavier (slower; tune context and parallelism)
- `qwen2.5:7b`
- `qwen2.5-coder:7b`
- `mistral:7b`
- `gemma2:2b`
- `gemma:2b`
- `gemma:7b`
- `llama3.1:8b`

### Coder-focused local models
- `qwen2.5-coder:1.5b`
- `qwen2.5-coder:3b`
- `qwen2.5-coder:7b`
- `deepseek-coder:1.3b`
- `deepseek-coder:6.7b`

### Notes for tool-calling workflows
- In OpenClaw agent mode, prefer models known to support tool/function calling reliably.
- Practical defaults: `qwen2.5:3b` or `llama3.2:3b`.

## RAM/Speed Practical Bands (Pi 5, 8GB)

- Sub-2B models: best latency and stability.
- 3B to 4B models: solid balance for local fallback.
- 7B to 8B models: run-able, but slower; reduce context length for stability.
- >8B models: generally not practical for daily Pi-only usage.

## Recommended Ollama Runtime Settings

```bash
# Example values; tune for your setup
export OLLAMA_KEEP_ALIVE=-1
export OLLAMA_CONTEXT_LENGTH=4096
export OLLAMA_NUM_PARALLEL=1
```

## Model Management Commands

```bash
# Pull
ollama pull qwen2.5:3b
ollama pull llama3.2:3b

# Run
ollama run qwen2.5:3b

# List installed
ollama list

# Show running models
curl -s http://127.0.0.1:11434/api/ps | jq .
```

## Troubleshooting

### Gateway not responding
```bash
openclaw doctor
systemctl --user restart openclaw-gateway
journalctl --user -u openclaw-gateway -n 100 --no-pager
```

### Ollama unavailable
```bash
sudo systemctl restart ollama
journalctl -u ollama -n 100 --no-pager
```

### Stale gateway locks
```bash
rm -f ~/.openclaw/agents/main/sessions/*.lock
systemctl --user restart openclaw-gateway
```

### High system load
```bash
uptime
free -h
```

If load is consistently high, move to a smaller model and lower context length.

## Sanitized Placeholders

Use placeholders in docs/scripts instead of personal values:
- `<BOT_USERNAME>`
- `<PI_HOSTNAME>`
- `<PI_IP>`
- `<USER_HOME>`
- `<API_KEY_REDACTED>`
