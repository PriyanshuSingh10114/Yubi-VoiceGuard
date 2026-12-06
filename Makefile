.PHONY: run test benchmark demo clean
run:
	docker compose up --build
test:
	uv run --locked ruff check src tests scripts migrations
	uv run --locked pytest --basetemp=.test-tmp -q
	npm --prefix frontend ci
	npm --prefix frontend run lint
	npm --prefix frontend test
	npm --prefix frontend run build
benchmark:
	uv run --locked voiceguard benchmark --calls 10000
demo:
	uv run --locked python scripts/evaluation.py
clean:
	docker compose down
