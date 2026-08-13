# CareerMatch AI

An end-to-end job application intelligence platform: upload a resume and a
job description, get a genuine ML-predicted job category, a compatibility
score with skill-gap analysis, and a SHAP-based explanation of that score.

**Status:** all planned milestones are implemented — ML pipeline, FastAPI
backend, React + TypeScript frontend, Docker/docker-compose, and CI. What's
left is *running* everything end-to-end in a real environment (this was
built in a sandbox with no internet access — see the "not yet
executed" notes throughout) — see [Roadmap](#roadmap).

## Why this exists

This is a portfolio project built to demonstrate a real supervised ML
pipeline end-to-end (not an LLM wrapper), plus the backend/frontend/infra
work to ship it as a usable product.

## Repository layout

```
careermatch-ai/
├── ml/                       # training pipeline (this milestone)
│   ├── src/
│   │   ├── config.py         # paths, seeds, split ratios, hyperparams
│   │   ├── skills_taxonomy.py# curated skills dictionary for extraction
│   │   ├── text_parsing.py   # skill/education/experience/responsibility extraction
│   │   ├── download_data.py  # pulls the Kaggle dataset via API
│   │   ├── preprocessing.py  # cleaning + leakage-safe train/val/test split
│   │   ├── features.py       # TF-IDF + sentence embeddings + structured features
│   │   ├── train.py          # trains & compares LogReg / RandomForest / XGBoost
│   │   ├── evaluate.py       # metrics + confusion matrix, reusable standalone
│   │   └── match_score.py    # resume<->JD compatibility scoring + SHAP
│   ├── tests/                # pytest unit tests
│   ├── data/{raw,processed}/ # gitignored; populated by `make data` / `make split`
│   └── artifacts/            # gitignored; trained model + metrics land here
├── backend/                  # FastAPI service (this milestone)
│   ├── app/
│   │   ├── core/             # config, logging, DB session, exceptions, shared enums
│   │   ├── models/           # SQLAlchemy ORM (Resume, JobDescription, Application)
│   │   ├── schemas/          # Pydantic request/response models + validation
│   │   ├── services/         # business logic (PDF parsing, ML inference, matching,
│   │   │                     #  application tracking, analytics) -- framework-agnostic
│   │   ├── api/routes/       # thin route handlers, one file per resource
│   │   └── main.py           # app factory, middleware, router wiring
│   └── tests/                # pytest unit tests
├── frontend/                 # React + TypeScript dashboard (this milestone)
│   └── src/
│       ├── api/               # typed fetch client, one module per backend resource
│       ├── types/              # TS interfaces mirroring backend Pydantic schemas
│       ├── components/         # upload form, match gauge, skill-gap chips, SHAP chart, table
│       └── pages/               # Dashboard, Analyze, Applications
├── docker/                   # backend/frontend Dockerfiles + docker-compose + nginx.conf
├── .github/workflows/ci.yml  # lint + unit tests for all three sub-projects
├── ruff.toml                 # shared Python lint config (ml/ + backend/)
├── requirements-dev.txt      # lint-only deps (ruff)
└── Makefile
```

## Dataset

**Source:** ["Resume Dataset" by snehaanbhawal on Kaggle](https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset)
— a real, human-labeled corpus of resumes across ~25 job categories
(`Category`, `Resume`/`Resume_str` columns). This is a widely used dataset
for resume classification research, not scraped or invented for this
project. License: check the current Kaggle dataset page before
redistribution (it's user-uploaded; terms can change).

**Why this dataset:** it provides genuine ground-truth category labels at
a scale (thousands of rows) large enough to support a real stratified
train/val/test split and to observe actual class imbalance, satisfying
the "predict job category" requirement with a real supervised task
rather than a hand-labeled toy set.

**Compatibility scoring is a different story, and we're explicit about
it:** there is no public, reliably licensed dataset of real
`(resume, job posting, human match score)` triples. The compatibility
score therefore combines three transparent, non-learned signals — TF-IDF
cosine similarity, embedding cosine similarity, skill overlap ratio — via
a small logistic regression calibration layer trained on
*programmatically constructed* pairs (same-category resumes = positive,
different-category = negative). That's weak supervision, not human
judgment, and `ml/artifacts/match_calibration_metadata.json` says so
explicitly once generated. The deterministic weighted-sum score (not the
calibration model) is what's shown to users as the primary match score,
specifically so it stays fully auditable.

### Dataset setup (required before training)

This sandbox environment has no outbound internet access, so the dataset
could not be downloaded during development — `make data` needs to be run
in an environment with internet access (your machine, a CI runner, etc.):

1. Create a Kaggle account if you don't have one.
2. Go to `https://www.kaggle.com/settings` → API → "Create New Token".
   This downloads `kaggle.json`.
3. `mkdir -p ~/.kaggle && mv ~/Downloads/kaggle.json ~/.kaggle/ && chmod 600 ~/.kaggle/kaggle.json`
4. `make data` (downloads + extracts to `ml/data/raw/UpdatedResumeDataSet.csv`)

## ML methodology

1. **Split first, fit second.** `preprocessing.py` deduplicates and
   stratified-splits (70/15/15 train/val/test) on `Category` *before*
   any vectorizer or embedding model is fit. `features.py` fits TF-IDF
   only on train and `.transform()`s val/test — the most common source
   of silent leakage in text-classification pipelines is fitting a
   vectorizer on the full dataset before splitting, so we split first.
2. **Features:** TF-IDF (word 1-2 grams, 5000 features) + `all-MiniLM-L6-v2`
   sentence embeddings (384-dim, captures semantic similarity beyond exact
   vocabulary) + 4 structured features derived from `text_parsing.py`
   (skill count, years of experience, has-degree flag, responsibility
   count), concatenated into one dense feature matrix.
3. **Class imbalance:** classes with fewer than `MIN_CLASS_COUNT_FOR_SMOTE`
   (40) training examples are upsampled with SMOTE on the numeric feature
   matrix; larger classes use `class_weight="balanced"` instead, since
   SMOTE on already-plentiful classes mostly adds synthetic noise rather
   than signal.
4. **Models compared:** Logistic Regression, Random Forest, XGBoost — all
   trained on the identical feature matrix for a fair comparison.
5. **Model selection:** best model chosen by **macro-F1 on the validation
   set** (not accuracy — classes are imbalanced, and macro-F1 penalizes
   ignoring minority categories the way accuracy doesn't; not test — test
   is touched exactly once, for the final reported number).
6. **Reporting:** accuracy, macro/weighted precision/recall/F1, per-class
   report, and a confusion matrix are all written to `ml/artifacts/metrics/`
   by `train.py` actually running — nothing in that directory is
   hand-typed. `model_comparison.json` shows all three models' validation
   metrics side by side, not just the winner.
7. **Explainability:** SHAP's exact linear explainer runs on the 3-feature
   compatibility calibration model, so every match score can show *why*
   (e.g. "+0.18 from skill overlap, −0.04 from embedding similarity").

### Results

Not yet populated — training has not been run (no internet access
in the development sandbox; see Dataset setup above). Run:

```
make train        # category classifier: LogReg vs RandomForest vs XGBoost
make train-match   # compatibility calibration model
```

and this section will be replaced with the actual contents of
`ml/artifacts/metrics/model_comparison.json` and
`ml/artifacts/metrics/test_metrics_final.json`, plus the confusion
matrix image. No numbers are fabricated in their place.

## Backend (FastAPI)

REST API over the ML pipeline: upload/parse resumes and job descriptions,
run predictions and compatibility scoring, and track applications through
a pipeline (saved → applied → interviewing → offer/rejected/withdrawn).

### Endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/resumes` | Upload a PDF resume; extracts text, parses skills/education/experience, and (if a model is trained) predicts category. |
| `GET` | `/api/resumes/{id}`, `/api/resumes` | Fetch one / list resumes. |
| `POST` | `/api/jobs` | Submit a pasted job description; parses skills/education/responsibilities ("job analysis"). |
| `GET` | `/api/jobs/{id}`, `/api/jobs` | Fetch one / list jobs. |
| `POST` | `/api/predict` | Predict job category for a stored resume (`resume_id`) or raw text (`resume_text`) — exactly one required. |
| `POST` | `/api/matches` | Full compatibility score: match_score, calibrated_probability, similarity signals, skill gap, SHAP explanation. |
| `GET` | `/api/matches/skill-gap` | Matched/missing/extra skills only, for callers that don't need the full match payload. |
| `POST` | `/api/applications` | Track a (resume, job) pair; computes and freezes the match score at creation time. |
| `GET` `/PATCH` `/DELETE` | `/api/applications[/{id}]` | List (filterable by status, paginated) / update status+notes / remove. |
| `GET` | `/api/analytics/dashboard` | Counts, average match score, status breakdown, most common matched/missing skills — powers the dashboard. |
| `GET` | `/api/health` | Liveness probe; also reports whether the trained model is currently loadable. |

### Key decisions

- **Services are framework-agnostic.** `app/services/*.py` never import
  FastAPI; they raise domain exceptions (`app/core/exceptions.py`:
  `NotFoundError`, `ValidationError`, `ModelNotAvailableError`, etc.)
  that `main.py` registers handlers for, translating each to the right
  HTTP status and a consistent JSON error shape (`{"error", "message",
  "details"}`). Keeps business logic testable without spinning up the
  API layer.
- **One feature-engineering code path.** `ml_inference_service.py`
  imports `ml.src.features.transform` directly rather than
  reimplementing feature construction in the backend — inference and
  training can't silently drift apart because there's only one
  implementation. Model artifacts are loaded once per process
  (module-level singleton with a lock) since reloading the embedding
  model per request would be far too slow.
- **Match score reuses the same TF-IDF vectorizer** the category model
  was trained with (`ml_inference_service.get_vectorizer()`), so
  category prediction and compatibility scoring aren't each fitting/
  loading their own copy.
- **Application scores are frozen at creation time,** not recomputed on
  every read — a tracked application keeps the score it had when the
  user saved it, even if the models are retrained later.
- **Sync SQLAlchemy over async**, and `Base.metadata.create_all()` at
  startup over Alembic migrations — both are deliberate scope choices
  for a project this size (see `database.py` docstring); Alembic is the
  natural next step before any schema change ships to a live database.
- **PATCH uses `exclude_unset`,** not `is not None` checks, so
  `{"notes": null}` can explicitly clear a field while omitting `notes`
  leaves it untouched — a common correctness gap in hand-rolled PATCH
  handlers.

### Running it

Backend imports (`from app...`) expect `backend/` on `sys.path`, and
services import `ml.src.*` directly, so the repo root needs to be on
`sys.path` too — `make backend-run` / `make backend-test` set
`PYTHONPATH` and `--app-dir` so both resolve without restructuring
either package.

```bash
make backend-install
createdb careermatch   # or `docker compose -f docker/docker-compose.yml up db` for just Postgres
cp .env.example .env   # edit DATABASE_URL etc.
make backend-run       # http://localhost:8000/docs for interactive API docs
```

(To run the whole stack containerized instead of just the backend locally,
skip straight to [Docker](#docker) below.)

Resume upload and `/predict`/`/matches` require `make train` (and
`make train-match`) to have been run first — see ML methodology above.
Without trained artifacts, those endpoints return `503
ModelNotAvailableError` with a clear message rather than crashing.

## Frontend (React + TypeScript)

Three pages, wired to the backend via a small typed fetch client
(`src/api/client.ts` — no axios dependency needed for this scope):

- **Dashboard** — total resumes/jobs/applications analyzed, average match
  score, an applications-by-status bar chart, and the most common
  matched/missing skills across everything tracked so far.
- **Analyze** — the core workflow: upload a resume (PDF), paste a job
  description, then compute the match. Shows the match score as a large
  color-coded gauge (green ≥70, amber ≥40, red below), the calibration
  model's probability alongside it (kept visually secondary — see
  `MatchScoreGauge.tsx`), a three-column matched/missing/extra skills
  breakdown, and the SHAP explanation as a horizontal bar chart (green
  bars pushed the score up, red pulled it down). A "Track this
  application" button persists it.
- **Applications** — every tracked (resume, job) pair with its frozen
  match score, a status dropdown (saved/applied/interviewing/offer/
  rejected/withdrawn) that updates in place, and a status filter.

### Key decisions

- **Types mirror the backend's wire format exactly** (`src/types/index.ts`
  uses the same snake_case field names as the Pydantic response models)
  rather than introducing a camelCase mapping layer that could drift out
  of sync with `backend/app/schemas/*.py` without anyone noticing.
- **`@tanstack/react-query`** handles all server state (loading/error/
  caching/invalidation) instead of hand-rolled `useEffect` + `useState`
  data fetching — e.g. updating an application's status invalidates the
  `["applications"]` query so the table refreshes automatically.
- **No component library / Tailwind.** Given this milestone couldn't be
  build-verified in the development sandbox (see below), pulling in a
  larger styling toolchain would add failure surface without a way to
  confirm it renders correctly. Styling is plain CSS with design tokens
  (`src/index.css`) — a smaller, more auditable surface.
- **Applications table shows short resume/job IDs, not filenames/titles.**
  `ApplicationResponse` only carries `resume_id`/`job_id`; showing
  human-readable names would mean an N+1 fetch per row. Noted in
  `ApplicationsTable.tsx` as a natural backend follow-up (nest resume/job
  summaries directly in the response).

### Running it

```bash
make frontend-install
cp frontend/.env.example frontend/.env.local   # points at the backend's /api
make frontend-run    # http://localhost:5173, requires the backend running
```

## Docker

```bash
make train           # produces ml/artifacts/*.joblib on the host first --
                      #   see "Why training isn't in CI or Docker" below
make docker-up        # builds and starts db + backend + frontend
```

Then open `http://localhost:3000` (frontend, nginx-served) --
`http://localhost:8000/docs` is the backend's interactive API docs
directly, and `http://localhost:5432` is Postgres if you want to
connect with `psql` locally.

### Key decisions

- **Three services: `db` (Postgres), `backend` (FastAPI), `frontend`
  (nginx serving the built React app + reverse-proxying `/api/*` to
  `backend`).** The frontend is built with `VITE_API_BASE_URL=/api` (a
  relative path baked in at build time), so the browser only ever talks
  to nginx on port 3000 -- it never needs to know the backend's internal
  hostname or a separately published port. See `docker/nginx.conf`.
- **Both Dockerfiles build from the repo root** (`context: ..` in
  `docker-compose.yml`), not from `docker/`, because the backend image
  needs both `backend/` and `ml/` (it imports `ml.src.*` directly at
  inference time -- see the backend section above), and keeping build
  contexts consistent across all three images avoids surprises.
- **`ml/artifacts/` is volume-mounted read-only into the backend
  container**, not baked into the image. Retraining the model
  (`make train`) doesn't require rebuilding the backend image -- just
  `docker compose restart backend`. A full restart (not just waiting) is
  still required, though: `ml_inference_service.py` loads and caches
  artifacts once per process on first use, so a running container keeps
  serving the model it started with until restarted.
- **Why training isn't in CI or Docker:** `make train` needs Kaggle API
  credentials, downloads a real dataset, and takes real compute time --
  categorically different from "start the app." Both docker-compose and
  CI expect `ml/artifacts/` to already exist (or accept that
  prediction/matching endpoints return `503` until it does, which they
  do gracefully -- see `ModelNotAvailableError`).

## CI

`.github/workflows/ci.yml` runs three independent jobs on every push/PR
to `main`: ML (ruff + `ml/tests`), backend (ruff + `backend/tests`), and
frontend (eslint + `tsc --noEmit` + `vite build`). None of them run
`make train` (see above) or spin up a live Postgres -- the backend's
current test suite doesn't touch the database, so none was added
speculatively. Lint config is `ruff.toml` at the repo root (shared
between `ml/` and `backend/`) and `frontend/.eslintrc.cjs`.

**This workflow has not been run** — it was written and validated by
parsing it with `pyyaml` (confirms syntactically valid YAML, including
catching that unquoted `on:` parses as the boolean `True` under YAML
1.1 -- quoted as `"on":` here), not by pushing to GitHub Actions.
Confirm it goes green on the first real PR before relying on it as a
merge gate.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate  # requires Python 3.10+ --
    # backend/app/models/models.py and app/schemas/*.py use `X | None`
    # union syntax as live runtime annotations (PEP 604), not just inside
    # `from __future__ import annotations` files.
make ml-install
make data           # requires Kaggle credentials, see above
make train          # trains & compares models, saves best to ml/artifacts/
make train-match    # trains the compatibility calibration model
make ml-test         # runs the ML unit test suite
make backend-install
make backend-test    # runs the backend unit test suite
make frontend-install
make frontend-lint   # typecheck + eslint
pip install -r requirements-dev.txt && make lint   # ruff over ml/ + backend/
```

## Testing

`ml/tests/test_text_parsing.py` covers the dependency-free parsing logic
(skill/education/experience extraction) and was verified to pass (9/9)
during development. `ml/tests/test_preprocessing.py` covers cleaning,
deduplication, and stratified-split correctness — it requires
scikit-learn and is skipped automatically if that's not installed
(`pytest.importorskip`).

`backend/tests/` covers schema validation (`test_schemas.py`: PATCH/
predict "exactly one of X or Y" rules, text-length bounds), domain
exception status codes (`test_exceptions.py`), and PDF-parsing error
paths (`test_pdf_service.py`). None of these were executed during
development — the sandbox this was built in has no outbound internet, so
`fastapi`/`sqlalchemy`/etc. couldn't be installed (same constraint noted
in ML methodology). Every backend `.py` file was verified to be
syntactically valid (`python -m py_compile`) and reviewed for import
consistency, but `make backend-test` should be run in a real environment
before trusting it end-to-end.

The frontend has no automated tests yet (would be Vitest + React
Testing Library — a reasonable next addition, not included in this
milestone). Same sandbox constraint applies: no `npm install` meant
`vite build`/`tsc` couldn't actually run. Every `.ts`/`.tsx` file was
manually reviewed for import/type consistency against the backend
schemas, and a bracket/brace/paren balance check ran clean across all 25
source files -- but `make frontend-lint` (typecheck + eslint) hasn't
been run and should be the first thing you do after `npm install`. One
real bug was caught and fixed during review this way: `ResumeUpload.tsx`
and `JobDescriptionForm.tsx` referenced `React.ChangeEvent`/
`React.FormEvent` as types without importing the `React` namespace
(only named hooks were imported) -- fixed to import `ChangeEvent`/
`FormEvent` directly.

## Roadmap

- [x] Repo architecture
- [x] Dataset selection + acquisition script
- [x] Preprocessing + leakage-safe split
- [x] Feature engineering (TF-IDF + embeddings + structured)
- [x] Model training + comparison (LogReg / RF / XGBoost)
- [x] Compatibility scoring + SHAP explainability
- [x] FastAPI backend (resume upload, job analysis, prediction, skill-gap, application tracking)
- [x] PostgreSQL persistence via SQLAlchemy models
- [x] `.env.example` (backend + frontend)
- [x] React + TypeScript dashboard (Dashboard / Analyze / Applications)
- [x] Docker / docker-compose (db + backend + frontend, nginx reverse proxy)
- [x] GitHub Actions CI (lint + test, all three sub-projects)
- [x] Shared Python lint config (ruff) for `ml/` + `backend/`

**Everything above is written and internally consistent (verified via
`py_compile`, YAML parsing, manual review, and the dependency-free tests
that could actually run), but none of it has been executed end-to-end in
a real environment** — this was all built in a sandbox with no outbound
internet access, so `pip install`, `npm install`, `docker build`, and
pushing to GitHub Actions were all unavailable. Concretely, still to do:

- [ ] Run `make train` (needs Kaggle credentials) and populate real metrics
- [ ] Run `make backend-test` / `make frontend-lint` / `make lint` for real
- [ ] `docker compose -f docker/docker-compose.yml up --build` and confirm all
      three services actually come up healthy together
- [ ] Push and confirm `.github/workflows/ci.yml` goes green
- [ ] Commit a `frontend/package-lock.json` (`npm install` generates one;
      `frontend.Dockerfile` and CI both fall back to `npm install` without
      it, which works but isn't reproducible the way `npm ci` is)

And genuine scope left for later, not just verification:

- [ ] Alembic migrations (currently `create_all()` at startup)
- [ ] Frontend tests (Vitest + React Testing Library)
- [ ] Nest resume/job summaries in `ApplicationResponse` to avoid N+1 lookups on the Applications page
- [ ] A separate, manually-triggered training workflow with Kaggle secrets (see `.github/workflows/ci.yml`'s header comment)
- [ ] Deployment docs (this covers local Docker Compose only, not a real cloud target)
