# Performance Tuning

This repo includes a safe tuning script for Ollama service parameters.

## Show current state

```bash
./scripts/optimize_openclaw.sh show
```

## Apply recommended profile

```bash
./scripts/optimize_openclaw.sh apply --restart
```

Default profile:
- `OLLAMA_KEEP_ALIVE=-1`
- `OLLAMA_FLASH_ATTENTION=true`
- `OLLAMA_CONTEXT_LENGTH=4096`
- `OLLAMA_NUM_PARALLEL=1`
- `OLLAMA_MAX_LOADED_MODELS=1`

## Custom profile example

```bash
./scripts/optimize_openclaw.sh apply \
  --context-length 8192 \
  --num-parallel 1 \
  --max-loaded 1 \
  --flash-attention true \
  --restart
```

## Revert tuning

```bash
./scripts/optimize_openclaw.sh revert --restart
```

## Recommended workflow

1. Run benchmark baseline.
2. Apply tuning profile.
3. Run benchmark again.
4. Keep the profile only if p95 latency and stability improve.

