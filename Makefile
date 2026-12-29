.PHONY: install lint test run docker clean

install:
	pip install -r requirements-dev.txt

lint:
	ruff check .

test:
	pytest

run:
	uvicorn app.main:app --reload

docker:
	docker build -t pulsecheck .
	docker run -p 8000:8000 -v "$(PWD)/checks.yaml:/app/checks.yaml" pulsecheck

clean:
	rm -rf .pytest_cache .ruff_cache __pycache__ app/__pycache__ tests/__pycache__
