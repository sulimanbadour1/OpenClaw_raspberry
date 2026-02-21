SHELL := /bin/bash

.PHONY: help check repo-health security-check bootstrap setup configure status start stop restart health models monitor pi-check benchmark tune-show tune-apply tune-revert telemetry

help:
	@echo "open_claw_raspberry - command shortcuts"
	@echo ""
	@echo "Bootstrap and setup:"
	@echo "  make bootstrap      # full setup flow using .env"
	@echo "  make setup          # install/bootstrap host dependencies"
	@echo "  make configure      # apply .env into runtime env"
	@echo ""
	@echo "Runtime operations:"
	@echo "  make status         # service status"
	@echo "  make start          # start services"
	@echo "  make stop           # stop services"
	@echo "  make restart        # restart services"
	@echo "  make health         # consolidated health checks"
	@echo "  make check          # run health + security checks"
	@echo "  make repo-health    # repository health checks"
	@echo "  make security-check # repository security checks"
	@echo ""
	@echo "Models, metrics, tuning:"
	@echo "  make models         # local model catalog list"
	@echo "  make benchmark      # run performance benchmark"
	@echo "  make telemetry      # live Pi telemetry"
	@echo "  make tune-show      # show tuning profile state"
	@echo "  make tune-apply     # apply recommended tuning"
	@echo "  make tune-revert    # revert tuning profile"
	@echo ""
	@echo "Tools:"
	@echo "  make monitor        # GUI dashboard"
	@echo "  make pi-check       # hardware diagnostics"

check: repo-health security-check

repo-health:
	./scripts/repo_health_check.sh

security-check:
	./scripts/security_check.sh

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
