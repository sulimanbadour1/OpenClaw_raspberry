# open_claw_raspberry

Raspberry Pi-focused OpenClaw helper project with:
- `openclaw_model_monitor.py`: Tkinter dashboard for model/provider health.
- `check_openclaw_pi5.py`: Pi 5 diagnostics for GPIO/I2C/servo checks.
- `pi_open_claw.md`: operational setup notes.

## Requirements
- Python 3.9+
- Raspberry Pi OS (for hardware checks)
- OpenClaw CLI installed on the Pi

Optional Python packages:
- `pigpio`
- `smbus2`

Install optional deps:

```bash
python3 -m pip install -r requirements.txt
```

## Usage

### 1) Launch model monitor
```bash
python3 openclaw_model_monitor.py
```

### 2) Run Pi 5 diagnostics
```bash
python3 check_openclaw_pi5.py
```

Active servo movement test (optional):

```bash
python3 check_openclaw_pi5.py --active-servo-test --servo-pin 18
```

## Secrets
- Never commit real API keys.
- Use environment variables (`GEMINI_API_KEY`, `GROQ_API_KEY`, `CEREBRAS_API_KEY`, `OPENROUTER_API_KEY`).
- Copy `.env.example` to `.env` for local development if needed.

## Initialize and push

```bash
git init
git add .
git commit -m "Initial commit: open_claw_raspberry"
```

Then create a remote named `open_claw_raspberry` and push.
