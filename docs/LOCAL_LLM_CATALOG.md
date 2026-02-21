# Local LLM Catalog For Raspberry Pi 5

This list is practical for Pi-class hardware with Ollama. Actual throughput varies by quantization, context, and thermal limits.

## Fast/Small

- `qwen2.5:0.5b`
- `qwen2.5:1.5b`
- `qwen2.5:3b`
- `llama3.2:1b`
- `llama3.2:3b`
- `tinyllama:1.1b`
- `smollm2:135m`
- `smollm2:360m`
- `smollm2:1.7b`
- `phi3:mini`

## Balanced/Heavier

- `qwen2.5:7b`
- `qwen2.5-coder:7b`
- `mistral:7b`
- `gemma2:2b`
- `gemma:2b`
- `gemma:7b`
- `llama3.1:8b`

## Coder-focused

- `qwen2.5-coder:1.5b`
- `qwen2.5-coder:3b`
- `qwen2.5-coder:7b`
- `deepseek-coder:1.3b`
- `deepseek-coder:6.7b`

## Suggested Defaults

- Primary local fallback: `qwen2.5:3b`
- Secondary local fallback: `llama3.2:3b`
- Coder profile: `qwen2.5-coder:3b`

## Pull Commands

```bash
./scripts/local_models.sh pull-fast
./scripts/local_models.sh pull-coder
```

