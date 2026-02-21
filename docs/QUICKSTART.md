# Quickstart

## One-command bootstrap (after editing `.env`)

```bash
cp .env.example .env
nano .env
chmod +x scripts/*.sh
./scripts/bootstrap_full.sh --env-file .env
```

## Post-bootstrap checks

```bash
./scripts/stack.sh status
./scripts/healthcheck.sh
openclaw models list
```

## Local model prep

```bash
./scripts/local_models.sh pull-fast
```

## Optional: Baseline benchmark

```bash
python3 scripts/benchmark_openclaw.py --iterations 3 --warmup 1
./scripts/pi_telemetry.sh --once
```
