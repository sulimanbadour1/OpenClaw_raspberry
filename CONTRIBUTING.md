# Contributing

Thanks for improving this Raspberry Pi OpenClaw guidance repo.

## Contribution Scope

Good contributions:
- setup reliability improvements
- script safety and diagnostics
- documentation clarity for first-time Pi users
- performance/thermal observability improvements

## Local Validation

Run before opening a PR:

```bash
make check
make repo-health
make security-check
```

Manual equivalent:

```bash
bash -n scripts/*.sh
python3 -m py_compile openclaw_model_monitor.py check_openclaw_pi5.py scripts/benchmark_openclaw.py
```

## Security Expectations

- Do not commit real secrets.
- Keep examples redacted/placeholders only.
- Re-run checks in `SECURITY.md`.

## Pull Request Tips

- Keep changes focused and scoped.
- Update docs when behavior changes.
- Include command output snippets for operational changes when useful.
