# Benchmarking

Use the benchmark runner to measure OpenClaw command latency, agent responsiveness, and Ollama generation speed.

## Run benchmark

```bash
python3 scripts/benchmark_openclaw.py --iterations 5 --warmup 1
```

## Save JSON report

```bash
python3 scripts/benchmark_openclaw.py \
  --iterations 8 \
  --agent-timeout 60 \
  --output-json benchmarks/openclaw_benchmark_$(date +%F_%H%M%S).json
```

## Focus modes

```bash
# only command + agent
python3 scripts/benchmark_openclaw.py --skip-ollama

# only command + ollama
python3 scripts/benchmark_openclaw.py --skip-agent
```

## Interpreting results

- `openclaw_health` and `openclaw_models_list` should stay low-latency and stable.
- `openclaw_agent` p95 indicates real user-facing tail latency.
- `ollama_generate.tokens_per_second` helps compare local model/tuning profiles.
- Per-command temperature fields (`temp_pre`, `temp_post`, `temp_max`) show thermal impact.
- `throttle_events` > 0 indicates thermal/power throttling occurred during samples.
- Use multiple runs before/after tuning and compare p95, success rate, and temperature/load.

## Live telemetry while benchmarking

Run in a second terminal:

```bash
./scripts/pi_telemetry.sh --interval 2
```
