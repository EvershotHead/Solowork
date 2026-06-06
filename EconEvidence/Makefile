.PHONY: up down test lint build migrate samples sample-ingest policy-samples policy-sync test-policy

up:
	docker compose up --build

down:
	docker compose down

test:
	cd backend && pytest

lint:
	cd frontend && npm run lint

build:
	cd frontend && npm run build

migrate:
	cd backend && alembic upgrade head

samples:
	python scripts/generate_sample_data.py

sample-ingest:
	python scripts/run_sample_ingestion.py

policy-samples:
	python scripts/generate_policy_sample_data.py

policy-sync:
	python scripts/run_policy_sample_sync.py

test-policy:
	cd backend && pytest app/tests/test_policy_*.py
