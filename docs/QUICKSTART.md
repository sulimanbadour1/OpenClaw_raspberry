# Quickstart

Best for users who want a working OpenClaw-on-Pi setup quickly.

## 1) Bootstrap (after editing `.env`)

```bash
cp .env.example .env
nano .env
chmod +x scripts/*.sh
./scripts/bootstrap_full.sh --env-file .env
```

## 2) Verify services and config

```bash
./scripts/stack.sh status
./scripts/healthcheck.sh
openclaw models list
```

## 3) First end-to-end test

```bash
openclaw agent --session-id smoke --message "reply with ok"
```

## 4) Local model prep

```bash
./scripts/local_models.sh pull-fast
```

## 5) Optional baseline metrics

```bash
python3 scripts/benchmark_openclaw.py --iterations 3 --warmup 1
./scripts/pi_telemetry.sh --once
```

## Next

- For full details and manual setup: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/INSTALL_PI.md`
- For operations and maintenance: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/OPERATIONS.md`
