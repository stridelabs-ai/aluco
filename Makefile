.DEFAULT_GOAL := help
export PATH := $(CURDIR)/.tools/blood:$(PATH)
export BLOOD_CC ?= $(shell for c in clang-19 clang-20 clang-21 clang; do command -v $$c >/dev/null 2>&1 && echo $$c && break; done)
SOURCES := $(shell find core cli window -name '*.blood' 2>/dev/null) workspace.blood package.lock
PYTEST := uv run --locked --group test pytest

.PHONY: help setup build check lint test functional window pictures real dist all try clean

help:
	@printf '%s\n' \
	  'make setup       Install the pinned Blood compiler into .tools, and the Python test tools.' \
	  'make build       Build build/aluco.' \
	  'make test        Type check, lint and run the unit tests. Seconds.' \
	  'make functional  Run the built program against throwaway homes. Seconds.' \
	  'make window      Drive the real window the same way. Needs the graphics libraries.' \
	  'make pictures    Take a picture of every page, in build/pictures.' \
	  'make real        Check against the real npx skills and GitHub. Needs the network.' \
	  'make dist        Build the archive that install.sh takes. VERSION=X.Y.Z' \
	  'make all         Everything CI runs here.' \
	  'make try         Run aluco on a made-up machine, never on your own setup.'

setup:
	scripts/setup/blood.sh
	uv sync --locked --group test

build: build/aluco

build/aluco-window: $(SOURCES)
	@mkdir -p build
	blood build --dev aluco_window.main -o $@

# The window's tests, drawn off screen by any Vulkan driver, a software one included.
window: build build/aluco-window
	$(PYTEST) -n 2 -m window $(ARGS)

# Pictures of every page on the made-up machine, in build/pictures.
pictures: build build/aluco-window
	uv run --locked --group test python tests/pictures.py build/pictures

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
	$(PYTEST) -n auto -m 'not window and not network' $(ARGS)

# What people install, in dist/. Without a VERSION it's a test build of the one in the code.
VERSION ?= $(shell sed -n 's/^pub const VERSION.*"\(.*\)"$$/\1/p' core/version.blood)-test.0
dist:
	scripts/package/stage.sh $(VERSION) build/stage
	rm -rf dist
	scripts/package/archive.sh $(VERSION) build/stage dist

# Against the real npx skills and GitHub.
real: build
	$(PYTEST) -m network $(ARGS)

all: test functional window

clean:
	rm -rf build

try: build
	uv run --locked --group test python tests/try_machine.py build/try
