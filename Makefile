PYTHON ?= python3
PYTEST ?= $(PYTHON) -m pytest
RUFF ?= $(PYTHON) -m ruff

.PHONY: help install test lint format check demo validate-data netns-test clean

help:
	@printf '%s\n' \
	  'make install      install the package and development tools' \
	  'make test         run unit, property, schema and document tests' \
	  'make lint         run ruff check and format check' \
	  'make format       apply ruff formatting and safe lint fixes' \
	  'make check        run lint and tests' \
	  'make demo         regenerate synthetic inference results' \
	  'make validate-data validate committed JSON data against schemas' \
	  'make netns-test   run the optional isolated Linux namespace test' \
	  'make clean        remove local caches and build artifacts'

install:
	$(PYTHON) -m pip install -e '.[dev]'

test:
	$(PYTEST)

lint:
	$(RUFF) check .
	$(RUFF) format --check .

format:
	$(RUFF) format .
	$(RUFF) check --fix .

check: lint test

demo:
	$(PYTHON) -m forwarding_atlas.cli demo --out analysis/results

validate-data:
	$(PYTHON) -m forwarding_atlas.cli validate-data

netns-test:
	FORWARDING_ATLAS_NETNS=1 $(PYTEST) tests/test_netns.py -v

clean:
	rm -rf build dist .pytest_cache .ruff_cache .coverage htmlcov
	find . -type d -name '__pycache__' -prune -exec rm -rf {} +
	find . -type f -name '*.py[co]' -delete
