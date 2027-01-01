.DEFAULT_GOAL := help
export PATH := $(CURDIR)/.tools/blood:$(PATH)
export BLOOD_CC ?= $(shell for c in clang-19 clang-20 clang-21 clang; do command -v $$c >/dev/null 2>&1 && echo $$c && break; done)
SOURCES := $(shell find core cli window -name '*.blood' 2>/dev/null) workspace.blood package.lock
PYTEST := uv run --locked --group test pytest

.PHONY: help setup build check lint test functional all try clean

help:
	@printf '%s\n' \
	  'make setup       Install the pinned Blood compiler into .tools, and the Python test tools.' \
	  'make build       Build build/aluco.' \
	  'make test        Type check, lint and run the unit tests. Seconds.' \
	  'make functional  Run the built program against throwaway homes. Seconds.' \
	  'make all         Everything CI runs here.' \
	  'make try         Run aluco on a made-up machine, never on your own setup.'

setup:
	scripts/setup/blood.sh
	uv sync --locked --group test

build: build/aluco

build/aluco: $(SOURCES)
	@mkdir -p build
	blood build --dev aluco_cli.main -o $@

check:
	blood check

lint:
	blood lint

test: check lint
	blood test

functional: build
	$(PYTEST) -n auto $(ARGS)

all: test functional

clean:
	rm -rf build

try: build
	uv run --locked --group test python tests/try_machine.py build/try
