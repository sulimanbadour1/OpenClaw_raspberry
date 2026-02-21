# Install On Raspberry Pi

This guide is for users who want a reproducible, explicit setup process.

## Prerequisites

- Raspberry Pi with Raspberry Pi OS
- User with `sudo` access
- Terminal access (local or SSH)
- At least one provider API key or a local-only Ollama plan

## 1) Clone

```bash
git clone <your-repo-url> open_claw_raspberry
cd open_claw_raspberry
```

## 2) Add keys

```bash
cp .env.example .env
nano .env
```

Set only the keys you actually use.

## 3) Bootstrap host

```bash
chmod +x scripts/*.sh
./scripts/setup_pi_openclaw.sh
```

Optional flags:

```bash
./scripts/setup_pi_openclaw.sh --skip-apt
./scripts/setup_pi_openclaw.sh --try-install-openclaw
```

## 4) Configure gateway env

```bash
./scripts/configure_env.sh --env-file .env --restart-gateway
```

This writes:
- `~/.config/systemd/user/openclaw-gateway.service.d/env.conf`
- a managed export block in `~/.bashrc` (unless `--no-bashrc`)

## 5) Start services

```bash
./scripts/stack.sh restart
./scripts/healthcheck.sh
```

## 6) Validate models and agent

```bash
openclaw models list
openclaw agent --session-id smoke --message "health check reply with ok"
```

## 7) Optional tools

```bash
python3 openclaw_model_monitor.py
python3 check_openclaw_pi5.py
python3 scripts/benchmark_openclaw.py --iterations 3
./scripts/optimize_openclaw.sh show
./scripts/pi_telemetry.sh --once
```

## After Install

- Runtime configuration: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/CONFIGURATION.md`
- Daily operations: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/OPERATIONS.md`
- Performance work: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/BENCHMARKING.md`
