.PHONY: test mypy check build clean

test:
	python3 -m pytest tests/ -v

mypy:
	python3 -m mypy ucolor/

check: mypy test

build:
	python3 -m build

clean:
	rm -rf build/ dist/ *.egg-info ucolor/__pycache__ tests/__pycache__ .mypy_cache
