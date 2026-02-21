# FAQ

## Do I need cloud API keys?

No, you can run local-only with Ollama models.  
Cloud keys improve fallback coverage and response quality/latency depending on workload.

## Can I run this over SSH only?

Yes. All core workflows are terminal-first.  
The GUI monitor is optional.

## Is this an official OpenClaw repository?

This repo is a practical guidance toolkit for Pi deployments.  
It is designed to help users bootstrap, operate, and tune OpenClaw on Raspberry Pi.

## Which Pi models are supported?

Pi 5 is the primary target.  
Pi 4 can work with smaller local models and conservative settings.

## What if setup fails halfway?

Use:

```bash
./scripts/healthcheck.sh
./scripts/stack.sh status
./scripts/stack.sh logs gateway
```

Then follow `docs/TROUBLESHOOTING.md`.

## How do I benchmark and compare changes?

```bash
python3 scripts/benchmark_openclaw.py --iterations 5 --warmup 1
python3 scripts/benchmark_openclaw.py --output-json benchmarks/run_$(date +%F_%H%M%S).json
```

For thermal context:

```bash
./scripts/pi_telemetry.sh --interval 2
```

