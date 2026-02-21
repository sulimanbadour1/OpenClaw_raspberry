#!/usr/bin/env python3
"""OpenClaw Model Monitor - live dashboard with usage, limits, and connectivity."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import subprocess
import threading
import time
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any
from urllib import error as urlerror
from urllib import request as urlrequest

BG = "#1e1e2e"
BG2 = "#2a2a3e"
FG = "#cdd6f4"
GREEN = "#a6e3a1"
YELLOW = "#f9e2af"
RED = "#f38ba8"
BLUE = "#89b4fa"
MAUVE = "#cba6f7"
TEAL = "#94e2d5"
PEACH = "#fab387"
DIM = "#6c7086"

DEFAULT_REFRESH_SECONDS = 30
REFRESH_WORKERS = 6
API_TEST_WORKERS = 6
OPENROUTER_USAGE_TTL_SEC = 90
TEMP_WARN_C = 70.0
TEMP_CRIT_C = 80.0
COOLDOWN_PATH = Path("~/.openclaw/agents/main/agent/auth-profiles.json").expanduser()


@dataclass(frozen=True)
class ModelCheckSpec:
    provider: str
    rpm: int | None = None
    rpd: int | None = None
    tpm: int | None = None
    tpd: int | None = None
    check_url: str | None = None
    check_body: str | None = None


@dataclass(frozen=True)
class ApiResult:
    ok: bool
    latency_ms: int
    detail: str


@dataclass(frozen=True)
class CommandResult:
    stdout: str
    stderr: str
    code: int


MODEL_INFO: dict[str, ModelCheckSpec] = {
    "google/gemini-2.5-flash": ModelCheckSpec(
        provider="Google",
        rpm=10,
        rpd=250,
        tpm=250_000,
        check_url="https://generativelanguage.googleapis.com/v1beta/models?key={key}",
    ),
    "google/gemini-2.5-flash-lite": ModelCheckSpec(
        provider="Google",
        rpm=15,
        rpd=1_000,
    ),
    "groq/llama-3.3-70b-versatile": ModelCheckSpec(
        provider="Groq",
        rpm=30,
        rpd=1_000,
        tpm=12_000,
        check_url="https://api.groq.com/openai/v1/chat/completions",
        check_body='{"model":"llama-3.3-70b-versatile","messages":[{"role":"user","content":"hi"}],"max_tokens":1}',
    ),
    "cerebras/llama3.1-8b": ModelCheckSpec(
        provider="Cerebras",
        rpm=30,
        tpd=1_000_000,
        check_url="https://api.cerebras.ai/v1/chat/completions",
        check_body='{"model":"llama3.1-8b","messages":[{"role":"user","content":"hi"}],"max_tokens":1}',
    ),
    "openrouter/openrouter/free": ModelCheckSpec(
        provider="OpenRouter",
        rpd=50,
        check_url="https://openrouter.ai/api/v1/auth/key",
    ),
    "openrouter/openai/gpt-oss-120b:free": ModelCheckSpec(
        provider="OpenRouter",
        rpd=50,
    ),
    "ollama/qwen2.5:3b": ModelCheckSpec(
        provider="Ollama",
        rpm=-1,
        rpd=-1,
        check_url="http://127.0.0.1:11434/api/tags",
    ),
}


def load_api_keys() -> dict[str, str]:
    """Load API keys from environment first, then ~/.bashrc exports."""
    keys: dict[str, str] = {}
    key_name_pattern = re.compile(r"^[A-Z0-9_]+_API_KEY$")

    for key_name, value in os.environ.items():
        if key_name_pattern.match(key_name) and value:
            keys[key_name] = value

    bashrc = Path("~/.bashrc").expanduser()
    if not bashrc.exists():
        return keys

    pattern = re.compile(
        r"""^export\s+([A-Z0-9_]+_API_KEY)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s#]+))\s*(?:#.*)?$"""
    )
    try:
        for raw_line in bashrc.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            match = pattern.match(line)
            if not match:
                continue
            name = match.group(1)
            if name in keys:
                continue
            value = match.group(2) or match.group(3) or match.group(4) or ""
            if value:
                keys[name] = value
    except OSError:
        return keys

    return keys


KEYS = load_api_keys()
PROVIDER_KEY_HINTS: dict[str, tuple[str, ...]] = {
    "google": ("GOOGLE", "GEMINI"),
    "groq": ("GROQ",),
    "cerebras": ("CEREBRAS",),
    "openrouter": ("OPENROUTER",),
}


def load_provider_key_map() -> dict[str, str]:
    """
    Load optional provider-to-env mapping from OPENCLAW_PROVIDER_KEY_MAP.
    Format: "google:PROVIDER_A_API_KEY,openrouter:PROVIDER_B_API_KEY"
    """
    mapping_raw = os.environ.get("OPENCLAW_PROVIDER_KEY_MAP", "").strip()
    if not mapping_raw:
        return {}
    mapping: dict[str, str] = {}
    for pair in mapping_raw.split(","):
        item = pair.strip()
        if not item or ":" not in item:
            continue
        provider, env_name = item.split(":", 1)
        p = provider.strip().lower()
        e = env_name.strip()
        if p and e:
            mapping[p] = e
    return mapping


PROVIDER_KEY_MAP = load_provider_key_map()


def refresh_runtime_key_state() -> None:
    global KEYS, PROVIDER_KEY_MAP
    KEYS = load_api_keys()
    PROVIDER_KEY_MAP = load_provider_key_map()


def resolve_provider_key(provider_slug: str) -> str | None:
    provider = provider_slug.lower()

    mapped_name = PROVIDER_KEY_MAP.get(provider)
    if mapped_name:
        mapped_value = KEYS.get(mapped_name)
        if mapped_value:
            return mapped_value

    hints = PROVIDER_KEY_HINTS.get(provider, (provider.upper(),))
    for hint in hints:
        for env_name, env_val in KEYS.items():
            if hint in env_name:
                return env_val
    return None


def api_check(
    url: str,
    key: str | None = None,
    post_body: str | None = None,
    timeout: int = 5,
) -> ApiResult:
    """Test API connectivity."""
    started = time.time()
    try:
        if post_body:
            req = urlrequest.Request(url, data=post_body.encode("utf-8"), method="POST")
            req.add_header("Content-Type", "application/json")
        else:
            req = urlrequest.Request(url)

        if key:
            req.add_header("Authorization", f"Bearer {key}")

        with urlrequest.urlopen(req, timeout=timeout) as resp:
            _ = resp.read()
            latency = int((time.time() - started) * 1000)
            return ApiResult(ok=True, latency_ms=latency, detail="OK")
    except urlerror.HTTPError as exc:
        latency = int((time.time() - started) * 1000)
        message = f"HTTP {exc.code}"
        try:
            payload = exc.read().decode("utf-8", errors="ignore")
            obj = json.loads(payload)
            err = obj.get("error", "")
            if isinstance(err, dict):
                message = err.get("message", message)
            elif err:
                message = str(err)
        except Exception:
            pass

        # 429 confirms connectivity/auth but hits provider limit.
        if exc.code == 429:
            return ApiResult(ok=True, latency_ms=latency, detail="Rate limited (working)")
        return ApiResult(ok=False, latency_ms=latency, detail=f"HTTP {exc.code}: {message[:80]}")
    except Exception as exc:
        return ApiResult(ok=False, latency_ms=0, detail=str(exc)[:80])


def get_openrouter_usage(key: str) -> dict[str, Any] | None:
    try:
        req = urlrequest.Request("https://openrouter.ai/api/v1/auth/key")
        req.add_header("Authorization", f"Bearer {key}")
        with urlrequest.urlopen(req, timeout=5) as resp:
            payload = json.loads(resp.read())
        data = payload.get("data", {})
        return {
            "limit": data.get("limit"),
            "usage": data.get("usage"),
            "remaining": data.get("limit_remaining"),
            "rate_limit": data.get("rate_limit", {}),
        }
    except Exception:
        return None


def get_cooldowns() -> dict[str, dict[str, Any]]:
    try:
        payload = json.loads(COOLDOWN_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}

    stats = payload.get("usageStats", {})
    result: dict[str, dict[str, Any]] = {}
    now_ms = int(time.time() * 1000)

    for profile_id, stat in stats.items():
        cooldown_until = int(stat.get("cooldownUntil", 0) or 0)
        disabled_until = int(stat.get("disabledUntil", 0) or 0)
        error_count = int(stat.get("errorCount", 0) or 0)
        last_used = int(stat.get("lastUsed", 0) or 0)
        in_cooldown = cooldown_until > now_ms
        disabled = disabled_until > now_ms
        if not (error_count or in_cooldown or disabled or last_used):
            continue

        provider = str(profile_id).split(":")[0]
        result[provider] = {
            "errorCount": error_count,
            "inCooldown": in_cooldown,
            "cooldownLeft": max(0, (cooldown_until - now_ms) // 1000),
            "disabled": disabled,
            "disabledLeft": max(0, (disabled_until - now_ms) // 1000),
            "lastUsed": last_used,
        }

    return result


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_temp_c(temp_text: str) -> float | None:
    """
    Parse `temp=52.3'C` style output.
    Returns None if parsing fails.
    """
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", temp_text or "")
    if not m:
        return None
    return safe_float(m.group(1), default=0.0)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("OpenClaw Model Monitor")
        self.configure(bg=BG)
        self.geometry("860x800")
        self.resizable(True, True)

        # Use Tk fixed font as a portable base.
        base_fixed = tkfont.nametofont("TkFixedFont")
        family = base_fixed.actual("family")
        self.bold = tkfont.Font(family=family, size=11, weight="bold")
        self.normal = tkfont.Font(family=family, size=10)
        self.small = tkfont.Font(family=family, size=9)
        self.tiny = tkfont.Font(family=family, size=8)
        self.heading = tkfont.Font(family=family, size=14, weight="bold")

        self.api_results: dict[str, ApiResult] = {}
        self._refresh_in_progress = False
        self._auto_after_id: str | None = None
        self._closed = False
        self._openrouter_usage_cache: dict[str, Any] | None = None
        self._openrouter_usage_cache_ts = 0.0
        self._openrouter_usage_cache_key = ""

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(200, self._refresh_all)

    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=16, pady=(12, 4))

        tk.Label(top, text="OpenClaw Model Monitor", font=self.heading, bg=BG, fg=MAUVE).pack(side="left")

        btn_frame = tk.Frame(top, bg=BG)
        btn_frame.pack(side="right")

        self.auto_var = tk.BooleanVar(value=True)
        self.auto_cb = tk.Checkbutton(
            btn_frame,
            text=f"Auto {DEFAULT_REFRESH_SECONDS}s",
            variable=self.auto_var,
            command=self._on_auto_toggle,
            font=self.tiny,
            bg=BG,
            fg=DIM,
            selectcolor=BG2,
            activebackground=BG,
            activeforeground=FG,
        )
        self.auto_cb.pack(side="left", padx=4)

        self.refresh_btn = tk.Button(
            btn_frame,
            text="Refresh",
            font=self.small,
            bg=BG2,
            fg=FG,
            activebackground=BLUE,
            activeforeground=BG,
            relief="flat",
            padx=12,
            pady=4,
            command=self._refresh_all,
        )
        self.refresh_btn.pack(side="left", padx=4)

        self.test_btn = tk.Button(
            btn_frame,
            text="Test All APIs",
            font=self.small,
            bg=BG2,
            fg=TEAL,
            activebackground=TEAL,
            activeforeground=BG,
            relief="flat",
            padx=12,
            pady=4,
            command=self._test_apis,
        )
        self.test_btn.pack(side="left", padx=4)

        self.restart_btn = tk.Button(
            btn_frame,
            text="Restart Gateway",
            font=self.small,
            bg=BG2,
            fg=YELLOW,
            activebackground=YELLOW,
            activeforeground=BG,
            relief="flat",
            padx=12,
            pady=4,
            command=self._restart_gateway,
        )
        self.restart_btn.pack(side="left", padx=4)

        self.status_bar = tk.Label(self, text="", font=self.small, bg=BG, fg=DIM, anchor="w")
        self.status_bar.pack(fill="x", padx=16, pady=(0, 4))

        tk.Frame(self, bg=DIM, height=1).pack(fill="x", padx=16, pady=4)

        info_frame = tk.Frame(self, bg=BG)
        info_frame.pack(fill="x", padx=16, pady=(4, 4))

        left_info = tk.Frame(info_frame, bg=BG)
        left_info.pack(side="left", fill="x", expand=True)

        self.active_label = tk.Label(left_info, text="Active Model: ...", font=self.bold, bg=BG, fg=GREEN, anchor="w")
        self.active_label.pack(fill="x")

        self.gateway_label = tk.Label(left_info, text="Gateway: ...", font=self.small, bg=BG, fg=DIM, anchor="w")
        self.gateway_label.pack(fill="x")

        self.ollama_label = tk.Label(left_info, text="Ollama: ...", font=self.small, bg=BG, fg=DIM, anchor="w")
        self.ollama_label.pack(fill="x")

        self.browser_label = tk.Label(left_info, text="Browser: ...", font=self.small, bg=BG, fg=DIM, anchor="w")
        self.browser_label.pack(fill="x")

        self.telegram_label = tk.Label(left_info, text="Telegram: ...", font=self.small, bg=BG, fg=DIM, anchor="w")
        self.telegram_label.pack(fill="x")

        self.system_label = tk.Label(left_info, text="System: ...", font=self.small, bg=BG, fg=DIM, anchor="w")
        self.system_label.pack(fill="x")

        tk.Frame(self, bg=DIM, height=1).pack(fill="x", padx=16, pady=4)

        canvas_frame = tk.Frame(self, bg=BG)
        canvas_frame.pack(fill="both", expand=True, padx=16, pady=(4, 12))

        self.canvas = tk.Canvas(canvas_frame, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.scroll_frame = tk.Frame(self.canvas, bg=BG)

        self.scroll_frame.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", lambda _: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind_all("<Button-5>", lambda _: self.canvas.yview_scroll(1, "units"))

    def _on_close(self) -> None:
        self._closed = True
        if self._auto_after_id is not None:
            try:
                self.after_cancel(self._auto_after_id)
            except Exception:
                pass
            self._auto_after_id = None
        try:
            self.canvas.unbind_all("<MouseWheel>")
            self.canvas.unbind_all("<Button-4>")
            self.canvas.unbind_all("<Button-5>")
        except Exception:
            pass
        self.destroy()

    def _on_auto_toggle(self) -> None:
        if self.auto_var.get():
            self._schedule_auto()
        else:
            self._cancel_auto()

    def _on_mousewheel(self, event: tk.Event) -> None:
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return
        self.canvas.yview_scroll(-1 * int(delta / 120), "units")

    @staticmethod
    def _run_cmd(argv: list[str], timeout: int = 10) -> CommandResult:
        try:
            proc = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return CommandResult(
                stdout=(proc.stdout or "").strip(),
                stderr=(proc.stderr or "").strip(),
                code=proc.returncode,
            )
        except Exception as exc:
            return CommandResult(stdout="", stderr=str(exc), code=1)

    def _cancel_auto(self) -> None:
        if self._auto_after_id is None:
            return
        try:
            self.after_cancel(self._auto_after_id)
        except Exception:
            pass
        self._auto_after_id = None

    def _schedule_auto(self) -> None:
        self._cancel_auto()
        if not self.auto_var.get() or self._closed:
            return
        self._auto_after_id = self.after(DEFAULT_REFRESH_SECONDS * 1000, self._refresh_all)

    def _refresh_all(self) -> None:
        if self._refresh_in_progress or self._closed:
            return
        self._refresh_in_progress = True
        self._cancel_auto()
        self.status_bar.config(text="Refreshing...")
        self.refresh_btn.config(state="disabled")
        threading.Thread(target=self._do_refresh, daemon=True).start()

    def _do_refresh(self) -> None:
        started = time.perf_counter()
        data: dict[str, Any] = {}

        collectors = [
            self._collect_gateway_status,
            self._collect_ollama_service_status,
            self._collect_ollama_runtime,
            self._collect_browser_status,
            self._collect_telegram_status,
            self._collect_model_inventory,
            self._collect_system_metrics,
        ]
        with ThreadPoolExecutor(max_workers=REFRESH_WORKERS) as pool:
            futures = [pool.submit(fn) for fn in collectors]
            for fut in as_completed(futures):
                try:
                    payload = fut.result()
                    if isinstance(payload, dict):
                        data.update(payload)
                except Exception:
                    # Individual collector failures should not break the dashboard refresh.
                    continue

        data["cooldowns"] = get_cooldowns()
        refresh_runtime_key_state()
        or_key = resolve_provider_key("openrouter")
        if or_key:
            usage = self._get_openrouter_usage_cached(or_key)
            if usage:
                data["openrouter_usage"] = usage
        data["refresh_ms"] = int((time.perf_counter() - started) * 1000)

        if not self._closed:
            self.after(0, lambda: self._update_ui(data))

    def _collect_gateway_status(self) -> dict[str, str]:
        gw = self._run_cmd(["systemctl", "--user", "is-active", "openclaw-gateway.service"])
        return {"gateway": gw.stdout or gw.stderr or "unknown"}

    def _collect_ollama_service_status(self) -> dict[str, str]:
        ollama_svc = self._run_cmd(["systemctl", "is-active", "ollama.service"])
        return {"ollama_service": ollama_svc.stdout or ollama_svc.stderr or "unknown"}

    def _get_openrouter_usage_cached(self, key: str) -> dict[str, Any] | None:
        now = time.time()
        if (
            self._openrouter_usage_cache
            and self._openrouter_usage_cache_key == key
            and (now - self._openrouter_usage_cache_ts) < OPENROUTER_USAGE_TTL_SEC
        ):
            return self._openrouter_usage_cache
        usage = get_openrouter_usage(key)
        if usage:
            self._openrouter_usage_cache = usage
            self._openrouter_usage_cache_ts = now
            self._openrouter_usage_cache_key = key
            return usage
        return self._openrouter_usage_cache

    def _collect_ollama_runtime(self) -> dict[str, str]:
        try:
            with urlrequest.urlopen("http://127.0.0.1:11434/api/ps", timeout=5) as resp:
                payload = json.loads(resp.read())
            models = payload.get("models", [])
            if models:
                model = models[0]
                size_gb = safe_float(model.get("size")) / 1e9
                return {
                    "ollama_model": str(model.get("name", "unknown")),
                    "ollama_size": f"{size_gb:.1f}GB" if size_gb > 0 else "",
                }
            return {"ollama_model": "none loaded", "ollama_size": ""}
        except Exception:
            return {"ollama_model": "unreachable", "ollama_size": ""}

    def _collect_browser_status(self) -> dict[str, Any]:
        out = self._run_cmd(["openclaw", "browser", "status", "--json"], timeout=8)
        try:
            data = json.loads(out.stdout)
            return {
                "browser": (
                    f"{data.get('detectedBrowser', '?')} | "
                    f"profile: {data.get('profile', '?')} | "
                    f"{'running' if data.get('running') else 'stopped'}"
                ),
                "browser_ok": bool(data.get("running")),
            }
        except Exception:
            fallback = out.stdout.splitlines()[0] if out.stdout else "unknown"
            return {"browser": fallback, "browser_ok": False}

    def _collect_telegram_status(self) -> dict[str, Any]:
        out = self._run_cmd(["openclaw", "channels", "status"], timeout=8)
        first_line = out.stdout.splitlines()[0] if out.stdout else (out.stderr or "unknown")
        lower = out.stdout.lower()
        found = "telegram" in lower
        ok = found and ("running" in lower or "connected" in lower or "active" in lower)
        return {"telegram": first_line, "telegram_ok": ok}

    def _collect_system_metrics(self) -> dict[str, Any]:
        temp_text = "unknown"
        temp_c: float | None = None
        throttled = "unknown"

        vcg_temp = self._run_cmd(["vcgencmd", "measure_temp"], timeout=5)
        if vcg_temp.code == 0 and vcg_temp.stdout:
            temp_text = vcg_temp.stdout
            temp_c = parse_temp_c(temp_text)
        else:
            thermal = Path("/sys/class/thermal/thermal_zone0/temp")
            if thermal.exists():
                try:
                    temp_c = int(thermal.read_text(encoding="utf-8").strip()) / 1000.0
                    temp_text = f"temp={temp_c:.1f}'C"
                except Exception:
                    temp_text = "unknown"

        vcg_throttled = self._run_cmd(["vcgencmd", "get_throttled"], timeout=5)
        if vcg_throttled.code == 0 and vcg_throttled.stdout:
            throttled = vcg_throttled.stdout

        try:
            load1, load5, load15 = os.getloadavg()
            load_txt = f"{load1:.2f},{load5:.2f},{load15:.2f}"
        except Exception:
            load_txt = "unknown"

        mem_avail_mb: float | None = None
        mem_total_mb: float | None = None
        try:
            with Path("/proc/meminfo").open(encoding="utf-8") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        mem_total_mb = int(line.split()[1]) / 1024.0
                    elif line.startswith("MemAvailable:"):
                        mem_avail_mb = int(line.split()[1]) / 1024.0
        except Exception:
            pass

        return {
            "temp_text": temp_text,
            "temp_c": temp_c,
            "throttled": throttled,
            "loadavg_text": load_txt,
            "mem_avail_mb": mem_avail_mb,
            "mem_total_mb": mem_total_mb,
        }

    def _collect_model_inventory(self) -> dict[str, Any]:
        models = self._run_cmd(["openclaw", "models", "list"], timeout=15)
        lines = models.stdout.splitlines()
        active_model = "unknown"
        model_list: list[dict[str, Any]] = []

        for line in lines:
            cleaned = line.strip()
            if not cleaned or cleaned.lower().startswith("model"):
                continue
            parts = re.split(r"\s{2,}", cleaned)
            if not parts:
                continue

            model_id = parts[0]
            tags = parts[5] if len(parts) >= 6 else (parts[-1] if len(parts) > 1 else "")
            default = "default" in tags
            fallback = "fallback" in tags
            missing = "missing" in tags
            configured = "configured" in tags

            auth_field = parts[4].strip().lower() if len(parts) >= 5 else ""
            auth_ok = auth_field in {"yes", "true", "ok", "configured"}

            order = 9999
            fallback_match = re.search(r"fallback#(\d+)", tags)
            if fallback_match:
                order = int(fallback_match.group(1))
            if default:
                order = 0
                active_model = model_id

            model_list.append(
                {
                    "id": model_id,
                    "order": order,
                    "default": default,
                    "fallback": fallback,
                    "configured": configured,
                    "missing": missing,
                    "auth": auth_ok,
                    "tags": tags,
                    "input": parts[1] if len(parts) >= 2 else "",
                    "ctx": parts[2] if len(parts) >= 3 else "",
                    "local": parts[3] if len(parts) >= 4 else "",
                }
            )

        model_list.sort(key=lambda item: (item["order"], item["id"]))
        return {
            "active_model": active_model,
            "model_list": model_list,
            "model_list_error": models.stderr if models.code != 0 else "",
        }

    def _update_ui(self, data: dict[str, Any]) -> None:
        self._refresh_in_progress = False

        gateway = data.get("gateway", "unknown")
        self.gateway_label.config(text=f"Gateway: {gateway}", fg=GREEN if gateway == "active" else RED)

        ollama_service = data.get("ollama_service", "unknown")
        ollama_model = data.get("ollama_model", "?")
        ollama_size = data.get("ollama_size", "")
        ollama_text = f"Ollama: {ollama_service}"
        if ollama_model not in {"?", "unreachable"}:
            ollama_text += f"  |  Loaded: {ollama_model}"
            if ollama_size:
                ollama_text += f" ({ollama_size})"
        self.ollama_label.config(text=ollama_text, fg=GREEN if ollama_service == "active" else RED)

        self.browser_label.config(
            text=f"Browser: {data.get('browser', 'unknown')}",
            fg=GREEN if data.get("browser_ok") else DIM,
        )
        self.telegram_label.config(
            text=f"Telegram: {data.get('telegram', 'unknown')}",
            fg=GREEN if data.get("telegram_ok") else RED,
        )
        temp_text = data.get("temp_text", "unknown")
        load_txt = data.get("loadavg_text", "unknown")
        mem_avail_mb = data.get("mem_avail_mb")
        mem_total_mb = data.get("mem_total_mb")
        throttled = data.get("throttled", "unknown")
        temp_c = data.get("temp_c")
        temp_color = DIM
        if isinstance(temp_c, (float, int)):
            if temp_c >= TEMP_CRIT_C:
                temp_color = RED
            elif temp_c >= TEMP_WARN_C:
                temp_color = YELLOW
            else:
                temp_color = GREEN
        mem_text = ""
        if isinstance(mem_avail_mb, (float, int)) and isinstance(mem_total_mb, (float, int)):
            mem_text = f" | MemAvail: {mem_avail_mb:.0f}/{mem_total_mb:.0f}MB"
        self.system_label.config(
            text=f"System: {temp_text} | Load: {load_txt}{mem_text} | {throttled}",
            fg=temp_color,
        )
        self.active_label.config(text=f"Active Model: {data.get('active_model', '?')}")

        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        for idx, model in enumerate(data.get("model_list", [])):
            self._build_model_card(model, idx, data)

        if data.get("model_list_error"):
            tk.Label(
                self.scroll_frame,
                text=f"models list error: {data['model_list_error']}",
                font=self.tiny,
                bg=BG,
                fg=RED,
                anchor="w",
                justify="left",
            ).pack(fill="x", pady=(6, 2))

        cooldowns = data.get("cooldowns", {})
        active_cooldowns = sum(1 for entry in cooldowns.values() if entry.get("inCooldown"))
        self.status_bar.config(
            text=(
                f"Last refreshed: {time.strftime('%H:%M:%S')}  |  "
                f"{len(data.get('model_list', []))} models  |  "
                f"Cooldowns: {active_cooldowns}  |  "
                f"Refresh: {data.get('refresh_ms', 0)}ms"
            )
        )
        self.refresh_btn.config(state="normal")
        self._schedule_auto()

    def _build_model_card(self, model: dict[str, Any], idx: int, data: dict[str, Any]) -> None:
        card = tk.Frame(self.scroll_frame, bg=BG2, padx=12, pady=8)
        card.pack(fill="x", pady=3)
        card.columnconfigure(0, weight=1)

        row1 = tk.Frame(card, bg=BG2)
        row1.pack(fill="x")

        if model["default"]:
            badge_text, badge_color = "PRIMARY", GREEN
        elif model["missing"]:
            badge_text, badge_color = "MISSING", RED
        elif model["fallback"]:
            badge_text, badge_color = f"FALLBACK #{model['order']}", YELLOW
        else:
            badge_text, badge_color = "CONFIGURED", DIM

        tk.Label(row1, text=badge_text, font=self.tiny, bg=badge_color, fg=BG, padx=6, pady=1).pack(
            side="left",
            padx=(0, 8),
        )
        tk.Label(row1, text=model["id"], font=self.bold, bg=BG2, fg=FG).pack(side="left")

        auth_color = GREEN if model["auth"] else RED
        tk.Label(
            row1,
            text="AUTH OK" if model["auth"] else "NO AUTH",
            font=self.tiny,
            bg=BG2,
            fg=auth_color,
        ).pack(side="right", padx=(8, 0))

        api_result = self.api_results.get(model["id"])
        if api_result:
            if api_result.ok:
                tk.Label(row1, text=f"{api_result.latency_ms}ms", font=self.tiny, bg=BG2, fg=GREEN).pack(
                    side="right",
                    padx=4,
                )
                if "rate limit" in api_result.detail.lower():
                    tk.Label(row1, text="RATE LIMITED", font=self.tiny, bg=YELLOW, fg=BG, padx=4).pack(side="right")
                else:
                    tk.Label(row1, text="ONLINE", font=self.tiny, bg=GREEN, fg=BG, padx=4).pack(side="right")
            else:
                tk.Label(
                    row1,
                    text=api_result.detail[:40] if api_result.detail else "OFFLINE",
                    font=self.tiny,
                    bg=RED,
                    fg=BG,
                    padx=4,
                ).pack(side="right")

        row2 = tk.Frame(card, bg=BG2)
        row2.pack(fill="x", pady=(4, 0))
        details: list[str] = []
        if model.get("input"):
            details.append(f"Input: {model['input']}")
        if model.get("ctx"):
            details.append(f"Ctx: {model['ctx']}")
        details.append("Local" if str(model.get("local", "")).strip().lower() == "yes" else "Cloud")
        tk.Label(row2, text="  |  ".join(details), font=self.tiny, bg=BG2, fg=DIM).pack(side="left")

        info = MODEL_INFO.get(model["id"])
        if info:
            row3 = tk.Frame(card, bg=BG2)
            row3.pack(fill="x", pady=(2, 0))
            limit_parts: list[str] = []
            if info.rpm == -1:
                limit_parts.append("Unlimited (local)")
            else:
                if info.rpm is not None:
                    limit_parts.append(f"RPM: {info.rpm}")
                if info.rpd is not None:
                    limit_parts.append(f"RPD: {info.rpd}")
                if info.tpm is not None:
                    limit_parts.append(f"TPM: {info.tpm:,}")
                if info.tpd is not None:
                    limit_parts.append(f"TPD: {info.tpd:,}")
            tk.Label(row3, text="Limits: " + "  |  ".join(limit_parts), font=self.tiny, bg=BG2, fg=TEAL).pack(
                side="left"
            )

        provider = str(model["id"]).split("/")[0]
        cooldown = data.get("cooldowns", {}).get(provider, {})
        if cooldown:
            row4 = tk.Frame(card, bg=BG2)
            row4.pack(fill="x", pady=(2, 0))
            parts: list[str] = []
            if cooldown.get("inCooldown"):
                parts.append(f"COOLDOWN {cooldown.get('cooldownLeft', 0)}s remaining")
            if cooldown.get("disabled"):
                parts.append(f"DISABLED {cooldown.get('disabledLeft', 0)}s remaining")
            if cooldown.get("errorCount"):
                parts.append(f"Errors: {cooldown.get('errorCount')}")
            last_used = int(cooldown.get("lastUsed", 0) or 0)
            if last_used:
                ago = max(0, int((time.time() * 1000 - last_used) / 1000))
                parts.append(f"Last used: {ago}s ago" if ago < 3600 else f"Last used: {ago // 3600}h ago")
            if parts:
                color = RED if cooldown.get("inCooldown") or cooldown.get("disabled") else PEACH
                tk.Label(row4, text="  |  ".join(parts), font=self.tiny, bg=BG2, fg=color).pack(side="left")

        if provider == "openrouter":
            usage = data.get("openrouter_usage")
            if usage:
                row5 = tk.Frame(card, bg=BG2)
                row5.pack(fill="x", pady=(2, 0))
                used = safe_float(usage.get("usage"))
                text = f"Credits used: ${used:.4f}"
                limit = usage.get("limit")
                if limit is not None:
                    limit_val = safe_float(limit)
                    remain_val = safe_float(usage.get("remaining"))
                    text += f"  |  Limit: ${limit_val:.2f}  |  Remaining: ${remain_val:.4f}"
                else:
                    text += "  |  Free tier (no credit limit)"
                tk.Label(row5, text=text, font=self.tiny, bg=BG2, fg=PEACH).pack(side="left")

    def _test_apis(self) -> None:
        self.test_btn.config(state="disabled", text="Testing...")
        threading.Thread(target=self._do_test, daemon=True).start()

    def _do_test(self) -> None:
        refresh_runtime_key_state()
        results: dict[str, ApiResult] = {}

        def run_one(model_id: str, spec: ModelCheckSpec) -> tuple[str, ApiResult] | None:
            if not spec.check_url:
                return None

            provider_slug = model_id.split("/")[0]
            key = resolve_provider_key(provider_slug)
            url = spec.check_url
            if "{key}" in url:
                if not key:
                    return model_id, ApiResult(ok=False, latency_ms=0, detail="No key configured")
                url = url.replace("{key}", key)
                return model_id, api_check(url=url, key=None, post_body=spec.check_body)
            else:
                return model_id, api_check(url=url, key=key, post_body=spec.check_body)

        with ThreadPoolExecutor(max_workers=API_TEST_WORKERS) as pool:
            futures = [pool.submit(run_one, model_id, spec) for model_id, spec in MODEL_INFO.items()]
            for fut in as_completed(futures):
                try:
                    payload = fut.result()
                except Exception:
                    continue
                if not payload:
                    continue
                model_id, result = payload
                results[model_id] = result

        provider_best: dict[str, ApiResult] = {}
        for model_id, result in results.items():
            provider = model_id.split("/")[0]
            if result.ok:
                provider_best[provider] = result

        for model_id in MODEL_INFO:
            if model_id in results:
                continue
            provider = model_id.split("/")[0]
            inherited = provider_best.get(provider)
            if inherited:
                results[model_id] = inherited

        self.api_results = results
        if not self._closed:
            self.after(0, self._finish_test)

    def _finish_test(self) -> None:
        self.test_btn.config(state="normal", text="Test All APIs")
        self._refresh_all()

    def _restart_gateway(self) -> None:
        self.restart_btn.config(state="disabled", text="Restarting...")

        def do_restart() -> None:
            lock_dir = Path("~/.openclaw/agents/main/sessions").expanduser()
            try:
                for lock_file in lock_dir.glob("*.lock"):
                    if lock_file.is_file():
                        lock_file.unlink(missing_ok=True)
            except Exception:
                pass

            self._run_cmd(["systemctl", "--user", "restart", "openclaw-gateway.service"], timeout=20)
            time.sleep(4)

            if self._closed:
                return
            self.after(0, lambda: self.restart_btn.config(state="normal", text="Restart Gateway"))
            self._do_refresh()

        threading.Thread(target=do_restart, daemon=True).start()


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
