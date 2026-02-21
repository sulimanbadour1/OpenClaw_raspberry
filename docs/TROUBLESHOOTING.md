# Troubleshooting

## Fast triage

```bash
./scripts/healthcheck.sh
./scripts/stack.sh status
./scripts/stack.sh logs gateway
./scripts/stack.sh logs ollama
```

## OpenClaw command missing

Symptom:
- `openclaw: command not found`

Actions:
1. Install OpenClaw CLI.
2. Ensure CLI path is in your shell `PATH`.
3. Re-run `./scripts/healthcheck.sh`.

## Ollama service not active

```bash
sudo systemctl restart ollama
systemctl is-active ollama
```

Then test local API:

```bash
curl -fsS http://127.0.0.1:11434/api/tags
```

## Gateway not active

```bash
systemctl --user restart openclaw-gateway
systemctl --user is-active openclaw-gateway
```

If still failing, view logs:

```bash
./scripts/stack.sh logs gateway
```

## API key issues

Validate `.env` keys:
- Keys should end with `_API_KEY`
- Re-apply:

```bash
./scripts/configure_env.sh --env-file .env --restart-gateway
```

## Thermal throttling or slow performance

Monitor live:

```bash
./scripts/pi_telemetry.sh --interval 2
```

If `throttled=0x...` is non-zero:
1. Improve cooling
2. Reduce model size
3. Lower concurrency/context settings
4. Re-run benchmark:

```bash
python3 scripts/benchmark_openclaw.py --iterations 5 --warmup 1
```

## Stale session lock files

```bash
rm -f ~/.openclaw/agents/main/sessions/*.lock
./scripts/stack.sh restart
```

