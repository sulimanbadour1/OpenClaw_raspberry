# Start Here

If you are trying OpenClaw on a Raspberry Pi for the first time, use this path.

## 1) What You Need

- Raspberry Pi (Pi 4 or Pi 5 recommended)
- Raspberry Pi OS with terminal access
- Internet access for setup
- At least one provider API key (or local-only mode with Ollama)

## 2) Pick Your Setup Path

- Fastest path: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/QUICKSTART.md`
- Full step-by-step: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/INSTALL_PI.md`

## 3) After Install

- Runtime config: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/CONFIGURATION.md`
- Service operations: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/OPERATIONS.md`

## 4) Validate It Works

Run:

```bash
./scripts/healthcheck.sh
openclaw models list
openclaw agent --session-id smoke --message "reply with ok"
```

## 5) Performance and Stability

- Benchmarks: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/BENCHMARKING.md`
- Tuning: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/PERFORMANCE_TUNING.md`
- Local models: `/Users/mpmp/Desktop/Projects/open_claw_pi/docs/LOCAL_LLM_CATALOG.md`

## 6) Security

Before sharing or pushing changes:
- `/Users/mpmp/Desktop/Projects/open_claw_pi/SECURITY.md`

