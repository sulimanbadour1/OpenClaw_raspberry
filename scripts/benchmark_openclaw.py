#!/usr/bin/env python3
"""Benchmark OpenClaw/Ollama performance on Raspberry Pi."""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class CommandSample:
    ok: bool
    elapsed_ms: float
    returncode: int
    stdout: str
    stderr: str
    temp_pre_c: float | None = None
    temp_post_c: float | None = None
    throttled_pre: str = ""
    throttled_post: str = ""


def run_cmd(argv: list[str], timeout: int) -> CommandSample:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        return CommandSample(
            ok=(proc.returncode == 0),
            elapsed_ms=elapsed_ms,
            returncode=proc.returncode,
            stdout=(proc.stdout or "").strip(),
            stderr=(proc.stderr or "").strip(),
        )
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        return CommandSample(
            ok=False,
            elapsed_ms=elapsed_ms,
            returncode=124,
            stdout=(exc.stdout or "").strip() if exc.stdout else "",
            stderr=f"timeout after {timeout}s",
        )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        return CommandSample(
            ok=False,
            elapsed_ms=elapsed_ms,
            returncode=1,
            stdout="",
            stderr=str(exc),
        )


def summarize(values: list[float]) -> dict[str, float]:
    if not values:
        return {}
    ordered = sorted(values)
    p95_index = min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))
    return {
        "count": float(len(values)),
        "min_ms": round(min(values), 2),
        "max_ms": round(max(values), 2),
        "mean_ms": round(statistics.mean(values), 2),
        "median_ms": round(statistics.median(values), 2),
        "p95_ms": round(ordered[p95_index], 2),
        "stdev_ms": round(statistics.pstdev(values), 2),
    }


def parse_temp_c(text: str) -> float | None:
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)", text or "")
    if not match:
        return None
    try:
        return float(match.group(1))
    except Exception:
        return None


def is_throttled(text: str) -> bool:
    match = re.search(r"0x([0-9a-fA-F]+)", text or "")
    if not match:
        return False
    try:
        return int(match.group(1), 16) != 0
    except Exception:
        return False


def read_pi_temp() -> str:
    cmd = run_cmd(["vcgencmd", "measure_temp"], timeout=4)
    if cmd.ok and cmd.stdout:
        return cmd.stdout
    thermal_path = Path("/sys/class/thermal/thermal_zone0/temp")
    if thermal_path.exists():
        try:
            c = int(thermal_path.read_text().strip()) / 1000.0
            return f"temp={c:.1f}'C"
        except Exception:
            return "unknown"
    return "unknown"


def read_pi_throttled() -> str:
    cmd = run_cmd(["vcgencmd", "get_throttled"], timeout=4)
    if cmd.ok and cmd.stdout:
        return cmd.stdout
    return "unknown"


def read_pi_telemetry() -> dict[str, Any]:
    temp_text = read_pi_temp()
    return {
        "temp_text": temp_text,
        "temp_c": parse_temp_c(temp_text),
        "throttled": read_pi_throttled(),
    }


def benchmark_command(
    name: str,
    argv: list[str],
    iterations: int,
    warmup: int,
    timeout: int,
    sample_telemetry: bool = True,
) -> dict[str, Any]:
    for _ in range(max(0, warmup)):
        run_cmd(argv, timeout=timeout)

    samples: list[CommandSample] = []
    for _ in range(iterations):
        pre = read_pi_telemetry() if sample_telemetry else {"temp_c": None, "throttled": ""}
        sample = run_cmd(argv, timeout=timeout)
        post = read_pi_telemetry() if sample_telemetry else {"temp_c": None, "throttled": ""}
        sample.temp_pre_c = pre.get("temp_c")
        sample.temp_post_c = post.get("temp_c")
        sample.throttled_pre = str(pre.get("throttled", ""))
        sample.throttled_post = str(post.get("throttled", ""))
        samples.append(sample)

    latencies = [s.elapsed_ms for s in samples]
    failures = [s for s in samples if not s.ok]
    temp_post = [s.temp_post_c for s in samples if isinstance(s.temp_post_c, (float, int))]
    temp_pre = [s.temp_pre_c for s in samples if isinstance(s.temp_pre_c, (float, int))]
    throttled_events = sum(1 for s in samples if is_throttled(s.throttled_post))
    summary = summarize(latencies)
    return {
        "name": name,
        "command": argv,
        "summary": summary,
        "temperature": {
            "pre_mean_c": round(statistics.mean(temp_pre), 2) if temp_pre else None,
            "post_mean_c": round(statistics.mean(temp_post), 2) if temp_post else None,
            "max_post_c": round(max(temp_post), 2) if temp_post else None,
            "throttled_events": throttled_events,
        },
        "success_rate": round((len(samples) - len(failures)) / max(1, len(samples)) * 100.0, 2),
        "failures": [
            {
                "returncode": s.returncode,
                "stderr": s.stderr[:200],
            }
            for s in failures
        ],
    }


def benchmark_ollama_generate(model: str, prompt: str, timeout: int) -> dict[str, Any]:
    payload = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "stream": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    pre = read_pi_telemetry()
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        elapsed_ms = (time.perf_counter() - started) * 1000
        body = json.loads(raw)
        post = read_pi_telemetry()
        eval_count = float(body.get("eval_count", 0) or 0)
        eval_duration_ns = float(body.get("eval_duration", 0) or 0)
        tok_per_s = 0.0
        if eval_count > 0 and eval_duration_ns > 0:
            tok_per_s = eval_count / (eval_duration_ns / 1_000_000_000.0)
        return {
            "ok": True,
            "elapsed_ms": round(elapsed_ms, 2),
            "model": model,
            "eval_tokens": int(eval_count),
            "eval_duration_ms": round(eval_duration_ns / 1_000_000.0, 2),
            "tokens_per_second": round(tok_per_s, 2),
            "temp_pre_c": pre.get("temp_c"),
            "temp_post_c": post.get("temp_c"),
            "throttled_post": post.get("throttled"),
            "response_preview": str(body.get("response", ""))[:120],
        }
    except urllib.error.URLError as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        post = read_pi_telemetry()
        return {
            "ok": False,
            "elapsed_ms": round(elapsed_ms, 2),
            "error": str(exc.reason),
            "temp_pre_c": pre.get("temp_c"),
            "temp_post_c": post.get("temp_c"),
            "throttled_post": post.get("throttled"),
        }
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        post = read_pi_telemetry()
        return {
            "ok": False,
            "elapsed_ms": round(elapsed_ms, 2),
            "error": str(exc),
            "temp_pre_c": pre.get("temp_c"),
            "temp_post_c": post.get("temp_c"),
            "throttled_post": post.get("throttled"),
        }


def system_snapshot() -> dict[str, Any]:
    load1, load5, load15 = os.getloadavg()
    mem_total_kb = 0
    mem_available_kb = 0
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem_total_kb = int(line.split()[1])
                elif line.startswith("MemAvailable:"):
                    mem_available_kb = int(line.split()[1])
    except Exception:
        pass
    tele = read_pi_telemetry()
    return {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "temperature": tele["temp_text"],
        "temperature_c": tele["temp_c"],
        "throttled": tele["throttled"],
        "loadavg": [round(load1, 2), round(load5, 2), round(load15, 2)],
        "mem_total_mb": round(mem_total_kb / 1024.0, 1) if mem_total_kb else None,
        "mem_available_mb": round(mem_available_kb / 1024.0, 1) if mem_available_kb else None,
    }


def print_section(title: str) -> None:
    print()
    print(title)
    print("-" * len(title))


def run(args: argparse.Namespace) -> dict[str, Any]:
    report: dict[str, Any] = {
        "meta": {
            "iterations": args.iterations,
            "warmup": args.warmup,
            "timeout_s": args.timeout,
            "agent_timeout_s": args.agent_timeout,
            "ollama_model": args.ollama_model,
        },
        "system": system_snapshot(),
        "benchmarks": [],
        "ollama_generate": None,
        "system_after": None,
    }

    checks = [
        ("openclaw_health", ["openclaw", "health"], args.timeout),
        ("openclaw_models_list", ["openclaw", "models", "list"], args.timeout),
        ("openclaw_channels_status", ["openclaw", "channels", "status"], args.timeout),
    ]
    if not args.skip_agent:
        checks.append(
            (
                "openclaw_agent",
                [
                    "openclaw",
                    "agent",
                    "--session-id",
                    args.agent_session_id,
                    "--message",
                    args.agent_message,
                ],
                args.agent_timeout,
            )
        )

    for name, argv, timeout_s in checks:
        report["benchmarks"].append(
            benchmark_command(
                name=name,
                argv=argv,
                iterations=args.iterations,
                warmup=args.warmup,
                timeout=timeout_s,
                sample_telemetry=args.sample_telemetry,
            )
        )

    if not args.skip_ollama:
        report["ollama_generate"] = benchmark_ollama_generate(
            model=args.ollama_model,
            prompt=args.ollama_prompt,
            timeout=args.agent_timeout,
        )

    report["system_after"] = system_snapshot()
    return report


def print_report(report: dict[str, Any]) -> None:
    print("OpenClaw Performance Benchmark")
    print("=" * 29)
    system = report["system"]
    print(
        f"Time: {system['timestamp']} | Temp: {system['temperature']} | "
        f"Load: {system['loadavg']} | MemAvailMB: {system['mem_available_mb']} | "
        f"{system.get('throttled', 'unknown')}"
    )

    print_section("Command Benchmarks")
    for item in report["benchmarks"]:
        summary = item.get("summary", {})
        if not summary:
            print(f"- {item['name']}: no data")
            continue
        print(
            f"- {item['name']}: "
            f"mean={summary['mean_ms']}ms "
            f"median={summary['median_ms']}ms "
            f"p95={summary['p95_ms']}ms "
            f"success={item['success_rate']}%"
        )
        temp = item.get("temperature", {})
        if temp:
            pre = temp.get("pre_mean_c")
            post = temp.get("post_mean_c")
            max_post = temp.get("max_post_c")
            print(
                f"  temp_pre={pre if pre is not None else 'n/a'}C "
                f"temp_post={post if post is not None else 'n/a'}C "
                f"temp_max={max_post if max_post is not None else 'n/a'}C "
                f"throttle_events={temp.get('throttled_events')}"
            )
        if item["failures"]:
            print(f"  failures={len(item['failures'])} last={item['failures'][-1]['stderr']}")

    print_section("Ollama Generate")
    oll = report.get("ollama_generate")
    if not oll:
        print("- skipped")
    elif not oll.get("ok"):
        pre = oll.get("temp_pre_c")
        post = oll.get("temp_post_c")
        print(
            f"- failed in {oll.get('elapsed_ms')}ms: {oll.get('error')} "
            f"(temp_pre={pre if pre is not None else 'n/a'}C "
            f"temp_post={post if post is not None else 'n/a'}C "
            f"{oll.get('throttled_post')})"
        )
    else:
        pre = oll.get("temp_pre_c")
        post = oll.get("temp_post_c")
        print(
            f"- model={oll['model']} elapsed={oll['elapsed_ms']}ms "
            f"tokens={oll['eval_tokens']} tok/s={oll['tokens_per_second']} "
            f"temp_pre={pre if pre is not None else 'n/a'}C "
            f"temp_post={post if post is not None else 'n/a'}C "
            f"{oll.get('throttled_post')}"
        )

    post = report.get("system_after")
    if post:
        print_section("Post-run System")
        print(
            f"Time: {post['timestamp']} | Temp: {post['temperature']} | "
            f"Load: {post['loadavg']} | MemAvailMB: {post['mem_available_mb']} | "
            f"{post.get('throttled', 'unknown')}"
        )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Benchmark OpenClaw and Ollama performance")
    p.add_argument("--iterations", type=int, default=5, help="Measured runs per command")
    p.add_argument("--warmup", type=int, default=1, help="Warmup runs per command")
    p.add_argument("--timeout", type=int, default=15, help="Timeout for quick commands (seconds)")
    p.add_argument("--agent-timeout", type=int, default=45, help="Timeout for agent/ollama runs (seconds)")
    p.add_argument("--agent-session-id", default="bench", help="OpenClaw session id for benchmark prompts")
    p.add_argument("--agent-message", default="Respond with: ok", help="Prompt used for OpenClaw agent benchmark")
    p.add_argument("--skip-agent", action="store_true", help="Skip openclaw agent benchmark")
    p.add_argument("--skip-ollama", action="store_true", help="Skip ollama /api/generate benchmark")
    p.add_argument(
        "--sample-telemetry",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Collect per-sample temperature/throttling metrics (default: enabled)",
    )
    p.add_argument("--ollama-model", default="qwen2.5:3b", help="Ollama model for generation test")
    p.add_argument("--ollama-prompt", default="Reply with ok.", help="Prompt for ollama generation benchmark")
    p.add_argument("--output-json", default="", help="Optional JSON output path")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    report = run(args)
    print_report(report)
    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print()
        print(f"Saved JSON report to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
