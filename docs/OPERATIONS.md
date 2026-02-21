# Operations Runbook

Use this file as the day-2 reference after setup is complete.

## Daily Checklist

```bash
./scripts/stack.sh status
./scripts/healthcheck.sh
make check
```

## Service Control

```bash
./scripts/stack.sh status
./scripts/stack.sh start
./scripts/stack.sh restart
./scripts/stack.sh stop
```

Component-scoped:

```bash
./scripts/stack.sh restart gateway
./scripts/stack.sh restart ollama
```

## Logs

```bash
./scripts/stack.sh logs gateway
./scripts/stack.sh logs ollama
./scripts/stack.sh logs gateway --follow
```

## Health

```bash
./scripts/healthcheck.sh
openclaw doctor
openclaw health
```

## Model Operations

```bash
./scripts/local_models.sh list
./scripts/local_models.sh pull-fast
./scripts/local_models.sh pull-coder
```

## Benchmarking

```bash
python3 scripts/benchmark_openclaw.py --iterations 5 --warmup 1
python3 scripts/benchmark_openclaw.py --output-json benchmarks/run_$(date +%F_%H%M%S).json
```

## Performance Tuning

```bash
./scripts/optimize_openclaw.sh show
./scripts/optimize_openclaw.sh apply --restart
./scripts/optimize_openclaw.sh revert --restart
```

## Live Pi Telemetry

```bash
./scripts/pi_telemetry.sh --interval 2
./scripts/pi_telemetry.sh --once
```

## Common Recovery Steps

```bash
# 1) restart stack
./scripts/stack.sh restart

# 2) clear stale gateway locks
rm -f ~/.openclaw/agents/main/sessions/*.lock

# 3) rerun health
./scripts/healthcheck.sh
```

## Backup Critical Local State

```bash
tar -czf "openclaw_backup_$(date +%F).tgz" \
  ~/.openclaw/openclaw.json \
  ~/.openclaw/workspace \
  ~/.config/systemd/user/openclaw-gateway.service.d
```
