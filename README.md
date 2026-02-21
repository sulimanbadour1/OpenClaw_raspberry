# OpenClaw on Raspberry Pi

Guidance-first starter repository for running OpenClaw on Raspberry Pi.

This repo is designed to be a practical entry point for:
- first-time OpenClaw users on Pi
- people migrating from ad-hoc shell commands to repeatable scripts
- anyone wanting baseline performance/thermal observability

## Start Here

1. Read `docs/START_HERE.md`
2. Follow `docs/QUICKSTART.md`
3. Use `docs/OPERATIONS.md` for day-2 operations

## What This Repo Provides

- Install/bootstrap scripts for Pi runtime setup
- Secure environment configuration workflow
- Service lifecycle controls (`start/stop/restart/status/logs`)
- Health checks and diagnostics
- Local model tooling and model catalog
- Benchmarking + thermal telemetry + tuning helpers
- Optional Tkinter dashboard for model/provider status

## Fast Path

```bash
git clone <your-repo-url> open_claw_raspberry
cd open_claw_raspberry
cp .env.example .env
nano .env
chmod +x scripts/*.sh
./scripts/bootstrap_full.sh --env-file .env
```

## Useful Commands

```bash
make help
make health
make benchmark
make telemetry
make tune-show
```

## Project Components

- `scripts/setup_pi_openclaw.sh`: host dependency/bootstrap setup
- `scripts/bootstrap_full.sh`: end-to-end setup flow
- `scripts/configure_env.sh`: apply local `.env` to shell + service
- `scripts/stack.sh`: service control for OpenClaw + Ollama
- `scripts/healthcheck.sh`: consolidated status checks
- `scripts/benchmark_openclaw.py`: latency and throughput benchmarking
- `scripts/pi_telemetry.sh`: live temp/load/throttle monitoring
- `openclaw_model_monitor.py`: optional GUI dashboard
- `check_openclaw_pi5.py`: hardware diagnostic checks

## Documentation Map

- `docs/START_HERE.md`
- `docs/QUICKSTART.md`
- `docs/INSTALL_PI.md`
- `docs/CONFIGURATION.md`
- `docs/OPERATIONS.md`
- `docs/LOCAL_LLM_CATALOG.md`
- `docs/BENCHMARKING.md`
- `docs/PERFORMANCE_TUNING.md`
- `docs/PI_OPENCLAW_GENERAL.md`
- `SECURITY.md`

## Security

- Never commit real secrets.
- Keep runtime keys in local `.env` and service overrides.
- Run checks in `SECURITY.md` before pushing.
