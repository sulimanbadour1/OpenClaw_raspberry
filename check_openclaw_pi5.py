#!/usr/bin/env python3
"""
OpenClaw hardware diagnostic for Raspberry Pi 5.

Default mode is non-invasive and only checks system/hardware access.
Use --active-servo-test to briefly move a servo on a GPIO pin.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import pathlib
import platform
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Iterable


@dataclass
class CheckResult:
    name: str
    status: str  # PASS, WARN, FAIL
    detail: str
    fix: str = ""


def read_text(path: str) -> str:
    try:
        return pathlib.Path(path).read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return ""


def has_module(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def run(cmd: Iterable[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    output = (proc.stdout or proc.stderr).strip()
    return proc.returncode, output


def check_pi_model() -> CheckResult:
    model = read_text("/proc/device-tree/model")
    if not model:
        return CheckResult(
            "Pi model",
            "WARN",
            "Could not read /proc/device-tree/model.",
            "Run this on your Pi directly (not inside a container/chroot).",
        )
    if "Raspberry Pi 5" in model:
        return CheckResult("Pi model", "PASS", f"Detected: {model}")
    return CheckResult(
        "Pi model",
        "WARN",
        f"Detected: {model}",
        "Script is tuned for Pi 5 but can still work on other Pi models.",
    )


def check_python() -> CheckResult:
    major, minor, micro = sys.version_info[:3]
    if (major, minor) >= (3, 9):
        return CheckResult("Python", "PASS", f"{major}.{minor}.{micro}")
    return CheckResult(
        "Python",
        "FAIL",
        f"{major}.{minor}.{micro}",
        "Use Python 3.9+ (`python3 --version`).",
    )


def check_gpio_devices() -> CheckResult:
    chips = sorted(pathlib.Path("/dev").glob("gpiochip*"))
    if chips:
        return CheckResult("GPIO devices", "PASS", ", ".join(str(c) for c in chips))
    return CheckResult(
        "GPIO devices",
        "FAIL",
        "No /dev/gpiochip* nodes found.",
        "Enable GPIO on the Pi OS image and ensure kernel drivers are loaded.",
    )


def check_groups() -> CheckResult:
    rc, groups = run(["id", "-nG"])
    if rc != 0:
        return CheckResult(
            "User groups",
            "WARN",
            "Could not read current user groups.",
            "Run `id -nG` manually and verify `gpio` / `i2c` membership.",
        )
    group_set = set(groups.split())
    missing = [g for g in ("gpio", "i2c") if g not in group_set]
    if not missing:
        return CheckResult("User groups", "PASS", f"Groups: {groups}")
    return CheckResult(
        "User groups",
        "WARN",
        f"Groups: {groups}",
        f"Add user to missing groups: {', '.join(missing)} then relogin.",
    )


def check_i2c_dev(bus: int) -> CheckResult:
    dev = f"/dev/i2c-{bus}"
    if os.path.exists(dev):
        return CheckResult("I2C device", "PASS", f"Found {dev}")
    return CheckResult(
        "I2C device",
        "WARN",
        f"Missing {dev}",
        "Enable I2C (`sudo raspi-config` -> Interface Options -> I2C).",
    )


def scan_i2c(bus: int, target_addr: int) -> CheckResult:
    if not has_module("smbus2"):
        return CheckResult(
            "I2C scan",
            "WARN",
            "Python module `smbus2` not installed; skipping scan.",
            "Install with `pip install smbus2`.",
        )
    try:
        from smbus2 import SMBus  # type: ignore

        found: list[int] = []
        with SMBus(bus) as smbus:
            for addr in range(0x03, 0x78):
                try:
                    smbus.write_quick(addr)
                    found.append(addr)
                except OSError:
                    continue
    except Exception as exc:  # pragma: no cover - hardware-dependent
        return CheckResult(
            "I2C scan",
            "WARN",
            f"Failed scan on bus {bus}: {exc}",
            "Check permissions and that I2C is enabled.",
        )

    if not found:
        return CheckResult(
            "I2C scan",
            "WARN",
            f"No devices responded on i2c-{bus}.",
            "Check wiring and power to your OpenClaw controller.",
        )

    hex_list = ", ".join(f"0x{x:02X}" for x in found)
    if target_addr in found:
        return CheckResult(
            "I2C scan",
            "PASS",
            f"Found devices: {hex_list}. Target 0x{target_addr:02X} is present.",
        )

    return CheckResult(
        "I2C scan",
        "WARN",
        f"Found devices: {hex_list}. Target 0x{target_addr:02X} missing.",
        "Set the correct --i2c-addr or re-check controller jumpers/wiring.",
    )


def check_pigpio_daemon() -> CheckResult:
    if not has_module("pigpio"):
        return CheckResult(
            "pigpio module",
            "WARN",
            "Python module `pigpio` not installed.",
            "Install with `pip install pigpio` (or apt package on Raspberry Pi OS).",
        )
    rc, _ = run(["pgrep", "-x", "pigpiod"])
    if rc == 0:
        return CheckResult("pigpiod daemon", "PASS", "pigpiod is running.")
    return CheckResult(
        "pigpiod daemon",
        "WARN",
        "pigpiod is not running.",
        "Start it with `sudo systemctl start pigpiod`.",
    )


def active_servo_test(pin: int, min_us: int, max_us: int, step_delay: float) -> CheckResult:
    if not has_module("pigpio"):
        return CheckResult(
            "Active servo test",
            "FAIL",
            "pigpio module is required for active test.",
            "Install `pigpio` and start `pigpiod`.",
        )
    try:
        import pigpio  # type: ignore
    except Exception as exc:
        return CheckResult("Active servo test", "FAIL", f"Import error: {exc}")

    pi = pigpio.pi()
    if not pi.connected:
        return CheckResult(
            "Active servo test",
            "FAIL",
            "Could not connect to pigpiod.",
            "Run `sudo systemctl start pigpiod` then retry.",
        )

    try:
        for pulse in (min_us, (min_us + max_us) // 2, max_us, (min_us + max_us) // 2):
            pi.set_servo_pulsewidth(pin, pulse)
            time.sleep(step_delay)
        detail = (
            f"Sent pulse sequence on GPIO{pin}: {min_us} -> {(min_us + max_us) // 2} "
            f"-> {max_us} -> {(min_us + max_us) // 2} us"
        )
        return CheckResult("Active servo test", "PASS", detail)
    except Exception as exc:  # pragma: no cover - hardware-dependent
        return CheckResult(
            "Active servo test",
            "FAIL",
            f"Failed while driving servo: {exc}",
            "Verify GPIO pin, power rail, and signal ground.",
        )
    finally:
        pi.set_servo_pulsewidth(pin, 0)
        pi.stop()


def print_report(results: list[CheckResult]) -> int:
    width = max(len(r.name) for r in results)
    score = {"PASS": 0, "WARN": 0, "FAIL": 0}
    for r in results:
        score[r.status] += 1
        print(f"[{r.status:<4}] {r.name:<{width}} : {r.detail}")
        if r.fix:
            print(f"       fix: {r.fix}")
    print()
    print(
        "Summary: "
        f"{score['PASS']} pass, {score['WARN']} warn, {score['FAIL']} fail "
        f"on {platform.platform()}"
    )
    return 0 if score["FAIL"] == 0 else 2


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="OpenClaw Pi 5 diagnostic")
    p.add_argument("--i2c-bus", type=int, default=1, help="I2C bus number (default: 1)")
    p.add_argument(
        "--i2c-addr",
        type=lambda x: int(x, 0),
        default=0x40,
        help="Expected I2C controller address (default: 0x40)",
    )
    p.add_argument("--servo-pin", type=int, default=18, help="GPIO pin for servo signal (BCM)")
    p.add_argument(
        "--active-servo-test",
        action="store_true",
        help="Actively move servo (requires pigpio + pigpiod).",
    )
    p.add_argument(
        "--min-us",
        type=int,
        default=1000,
        help="Minimum pulse width for active test in microseconds.",
    )
    p.add_argument(
        "--max-us",
        type=int,
        default=2000,
        help="Maximum pulse width for active test in microseconds.",
    )
    p.add_argument(
        "--step-delay",
        type=float,
        default=0.8,
        help="Delay between servo pulse steps in seconds.",
    )
    return p.parse_args()


def main() -> int:
    args = parse_args()
    if args.min_us < 500 or args.max_us > 2500 or args.min_us >= args.max_us:
        print("Invalid pulse settings: use 500 <= min-us < max-us <= 2500", file=sys.stderr)
        return 2

    checks = [
        check_pi_model(),
        check_python(),
        check_gpio_devices(),
        check_groups(),
        check_i2c_dev(args.i2c_bus),
        scan_i2c(args.i2c_bus, args.i2c_addr),
        check_pigpio_daemon(),
    ]

    if args.active_servo_test:
        checks.append(active_servo_test(args.servo_pin, args.min_us, args.max_us, args.step_delay))
    else:
        checks.append(
            CheckResult(
                "Active servo test",
                "WARN",
                "Skipped (safe mode).",
                "Use --active-servo-test when ready to move hardware.",
            )
        )

    return print_report(checks)


if __name__ == "__main__":
    raise SystemExit(main())
