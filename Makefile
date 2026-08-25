.PHONY: install run test lint

install:
	python -m pip install -e ".[dev]"

run:
	python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

test:
	python -m pytest -q

lint:
	python -m ruff check app tests
