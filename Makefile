SHELL := /bin/bash

.PHONY: bootstrap setup configure status start stop restart health models monitor pi-check benchmark tune-show tune-apply tune-revert telemetry

bootstrap:
	./scripts/bootstrap_full.sh --env-file .env

setup:
	./scripts/setup_pi_openclaw.sh

configure:
	./scripts/configure_env.sh --env-file .env

status:
	./scripts/stack.sh status

start:
	./scripts/stack.sh start

stop:
	./scripts/stack.sh stop

restart:
	./scripts/stack.sh restart

health:
	./scripts/healthcheck.sh

models:
	./scripts/local_models.sh list

benchmark:
	python3 scripts/benchmark_openclaw.py --iterations 5 --warmup 1

tune-show:
	./scripts/optimize_openclaw.sh show

tune-apply:
	./scripts/optimize_openclaw.sh apply --restart

tune-revert:
	./scripts/optimize_openclaw.sh revert --restart

telemetry:
	./scripts/pi_telemetry.sh --interval 2

monitor:
	python3 openclaw_model_monitor.py

pi-check:
	python3 check_openclaw_pi5.py
