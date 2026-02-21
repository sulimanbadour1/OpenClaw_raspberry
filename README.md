# OpenClaw on Raspberry Pi

Guidance-first starter repository for running OpenClaw on Raspberry Pi.

This repo is designed to be a practical entry point for:
- first-time OpenClaw users on Pi
- people migrating from ad-hoc shell commands to repeatable scripts
- anyone wanting baseline performance/thermal observability

## Start Here

1. Read `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/START_HERE.md`
2. Follow `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/QUICKSTART.md`
3. Use `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/OPERATIONS.md` for day-2 operations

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

- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/setup_pi_openclaw.sh`: host dependency/bootstrap setup
- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/bootstrap_full.sh`: end-to-end setup flow
- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/configure_env.sh`: apply local `.env` to shell + service
- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/stack.sh`: service control for OpenClaw + Ollama
- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/healthcheck.sh`: consolidated status checks
- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/benchmark_openclaw.py`: latency and throughput benchmarking
- `/Users/mpmp/Desktop/Projects/open_claw_pi/scripts/pi_telemetry.sh`: live temp/load/throttle monitoring
- `/Users/mpmp/Desktop/Projects/open_claw_pi/openclaw_model_monitor.py`: optional GUI dashboard
- `/Users/mpmp/Desktop/Projects/open_claw_pi/check_openclaw_pi5.py`: hardware diagnostic checks

## Documentation Map

- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/START_HERE.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/QUICKSTART.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/INSTALL_PI.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/CONFIGURATION.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/OPERATIONS.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/LOCAL_LLM_CATALOG.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/BENCHMARKING.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/PERFORMANCE_TUNING.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/PI_OPENCLAW_GENERAL.md`
- `/Users/mpmp/Desktop/Projects/open_claw_pi/SECURITY.md`

## Security

- Never commit real secrets.
- Keep runtime keys in local `.env` and service overrides.
- Run checks in `/Users/mpmp/Desktop/Projects/open_claw_pi/SECURITY.md` before pushing.
