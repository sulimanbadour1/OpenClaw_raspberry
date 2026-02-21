# open_claw_raspberry

Production-oriented OpenClaw toolkit for Raspberry Pi 5:
- automated bootstrap scripts
- secure env/service configuration
- health checks and service control
- local model management
- dashboard + hardware diagnostics

## Repo Layout

- `scripts/setup_pi_openclaw.sh`: install/prepare host dependencies and runtime folders
- `scripts/bootstrap_full.sh`: one-command setup + env apply + restart + health check
- `scripts/configure_env.sh`: load API keys from `.env` into shell + systemd user override
- `scripts/stack.sh`: start/stop/restart/status/logs for Ollama + OpenClaw gateway
- `scripts/healthcheck.sh`: consolidated operational checks
- `scripts/local_models.sh`: list/pull curated local LLM profiles
- `scripts/install_workspace_templates.sh`: install sanitized OpenClaw workspace starter files
- `scripts/benchmark_openclaw.py`: performance benchmark runner (OpenClaw + Ollama)
- `scripts/optimize_openclaw.sh`: apply/revert Ollama performance profile
- `scripts/pi_telemetry.sh`: live Pi telemetry (temp/load/throttle/clock/memory)
- `templates/`: secure examples for env and workspace content
- `docs/`: full install + operations documentation
- `openclaw_model_monitor.py`: Tkinter monitor dashboard
- `check_openclaw_pi5.py`: Pi hardware diagnostic script

## Quick Start (Pi)

```bash
git clone <your-repo-url> open_claw_raspberry
cd open_claw_raspberry

cp .env.example .env
# edit .env with real values

./scripts/setup_pi_openclaw.sh
./scripts/configure_env.sh --env-file .env
./scripts/stack.sh restart
./scripts/healthcheck.sh
```

## Dashboards and Checks

```bash
python3 openclaw_model_monitor.py
python3 check_openclaw_pi5.py
python3 check_openclaw_pi5.py --active-servo-test --servo-pin 18
./scripts/pi_telemetry.sh --interval 2
```

## Documentation

- `docs/INSTALL_PI.md`
- `docs/QUICKSTART.md`
- `docs/OPERATIONS.md`
- `docs/CONFIGURATION.md`
- `docs/LOCAL_LLM_CATALOG.md`
- `docs/BENCHMARKING.md`
- `docs/PERFORMANCE_TUNING.md`
- `docs/PI_OPENCLAW_GENERAL.md`
- `SECURITY.md`

## Security

- Never commit real API keys or tokens.
- Keep secrets in `.env` and systemd overrides only.
- Run pre-push checks from `SECURITY.md`.
