.PHONY: ml-install data split train train-match evaluate ml-test \
        backend-install backend-run backend-test \
        frontend-install frontend-run frontend-build frontend-lint \
        docker-up docker-down docker-build docker-logs \
        lint ml-lint backend-lint

# --- ML pipeline ---------------------------------------------------------

ml-install:
	pip install -r ml/requirements.txt

data:
	python -m ml.src.download_data

split:
	python -m ml.src.preprocessing

train: data split
	python -m ml.src.train

train-match: split
	python -m ml.src.match_score

evaluate:
	python -m ml.src.evaluate

ml-test:
	pytest ml/tests -v --cov=ml/src

# --- Backend ---------------------------------------------------------------
# Run all backend targets from the repo root so `ml.src.*` imports resolve.

backend-install:
	pip install -r backend/requirements.txt

backend-run:
	PYTHONPATH=. uvicorn app.main:app --reload --app-dir backend --port 8000

backend-test:
	PYTHONPATH=.:backend pytest backend/tests -v --cov=backend/app

# --- Frontend ---------------------------------------------------------------

frontend-install:
	cd frontend && npm install

frontend-run:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build

frontend-lint:
	cd frontend && npm run lint && npm run typecheck

# --- Docker -----------------------------------------------------------------

docker-build:
	docker compose -f docker/docker-compose.yml build

docker-up:
	docker compose -f docker/docker-compose.yml up --build

docker-down:
	docker compose -f docker/docker-compose.yml down

docker-logs:
	docker compose -f docker/docker-compose.yml logs -f

# --- Everything ---------------------------------------------------------

lint: ml-lint backend-lint frontend-lint

ml-lint:
	ruff check ml

backend-lint:
	ruff check backend
