# Implementation log

All eight phases have implementation artifacts. The laptop application has passed end-to-end testing. Full deployment verification is incomplete. See the final section for the remaining checks.

## Phase 1 • Foundation
Created docs/PLAN.md, pyproject.toml, backend dependencies, app/config.py, services/parser.py, scripts/ocr.ps1 and tests/test_parser.py. Initialized Git and a private 3.11 venv. Ran pip install -r backend/dev.txt, npm install, Ruff and python -m pytest -q. Early collection ran during installation. Three empty scan results were fixed with RGB conversion. 11 passed with English data. DOCX is one logical page and OCR quality depends on scan quality. Next, identity and persistence.

## Phase 2 • Backend
Added app/db.py, api/auth.py, api/documents.py, main.py, workers.py, Alembic migration and API fixtures. Ran alembic revision --autogenerate, upgrade head and pytest on SQLite and an isolated PostgreSQL 17 cluster. 14 passed per database after typing the Origin dependency and disposing pooled handles on Windows. Tested rotation, logout, mocked reset delivery, cross-user denial and storage cleanup. In-process jobs at this stage. SMTP delivery unverified. Next, classifier.

## Phase 3 • ML
Added ml/datasets, training/train.py, notebooks/Explore.ipynb, models (versioned joblib, reports, confusion plot), services/classifier.py and test_ml.py. Installed semantic.txt and ml/requirements.txt. Ran python ml/training/train.py with local MLflow SQLite tracking and pytest. Nine configurations, Linear SVM C=1 selected, 70/72 synthetic test cases correct, macro F1 0.97218. 15 tests passed. No classifier failures. Template reuse limits generalization. Next, filtered retrieval and citation evaluation.

## Phase 4 • RAG
Implemented app/rag, api/chat.py, ml/evaluation and tests/test_rag.py. Ran python ml/evaluation/evaluate.py using CPU MiniLM and embedded Qdrant. Replaced overly literal prompts with paraphrases and reran. Recall@3 and MRR@3 both 0.75 keyword, 1.0 semantic and hybrid on eight questions. 19 pytest tests passed. Local answers quote evidence. SSE sends validated chunks after generation, without provider token streaming. Live remote APIs untested. Next, integrate workers and extraction.

## Phase 5 • Processing and analytics
Reworked workers.py for Celery, retry and recovery. Added services/fields.py, api/analysis.py, api/stats.py, test_pipeline.py and registered routes. Ran python -m pytest -q, 22 passed with SQL, embedded Qdrant and a lexical test encoder. No new test failures. Real MiniLM measured separately. Standalone Redis/Celery and remote Qdrant still need service smoke checks. Next, React.

## Phase 6 • Frontend
Added Vite config, Tailwind, React Router, query client, shadcn-style Radix Button, public, auth and all workspace pages, themes and component tests. Ran npm run lint, tsc --noEmit, npm test, Prettier and npm run build. Five tests passed. Initial build warned about a 533 KB entry chunk. Selectors initially list the 100 newest processed files. Next, Chrome workflows and integration.

## Phase 7 • Integration
Added tests/test_controls.py, scripts/test_server.py, frontend/e2e, Playwright config, synthetic examples and six Chrome screenshots. Strengthened token and numeric grounding checks, isolated destructive database fixtures to a disposable test DB, added Redis query-vector cache, startup recovery, pagination for document selectors, and split motion code. Ran Ruff, alembic upgrade head/check, pytest --cov=app, npm run lint/build, npm test, npm run e2e, pip check, pip-audit and npm audit. 26 passed on SQLite and 26 on PostgreSQL, 87% backend statement coverage. 5 component tests passed (25.92% statement coverage of loaded files). Chrome workflow passed twice. Fixed ambiguous upload controls, Windows test server teardown permissions, narrow layout overlap and chunk size warning. Audits returned no known issues at run time. Deployment checks outstanding. Next, packaging and learning materials.

## Phase 8 • Distribution and study materials
Added Windows launcher, environment generator, admin command, Dockerfiles, Nginx, Compose base and dev overlay, GitHub Actions, smoke tests, README, ADR, API guide and schema, architecture diagrams, module walkthrough, screenshots, demo and portfolio copy, 60 questions with answers, MIT license for original code. Generated a private ignored .env. Used local Compose CLI config --quiet for both configurations, Ruff, a Windows Qdrant 1.20.3 server with real MiniLM, and the single-process server. Service test verified upsert, user filtering, payload rename and deletion. Readiness, root, workspace and Swagger responded successfully. The source bundle excludes local credentials and runtime caches.

## Still open before production use
- No Docker engine available. Both files parse with Compose, but building images, Celery/Redis delivery, the scheduler, Linux OCR and the full Compose smoke job are unverified. Hosted CI has not run.
- The local default is extractive. Provider integration code exists for Ollama, Gemini and OpenAI. No live provider account, local LLM or SMTP service was used. SSE chunks follow complete response verification. Semantic support for claims and prompt-injection resistance remain limited.
- The synthetic evaluation is small. Validate varied English layouts and independently labelled documents. Add stronger layout parsing, upload isolation, malware scanning, encrypted storage and operational restore drills before public use.
- Document progress uses polling. No online embedding migration, provider billing or distributed load testing. DOCX preview is extracted text. The frontend uses a locally implemented shadcn-style Radix component with Tailwind styling.

Next run docker compose up -d --build --wait and python scripts/smoke.py on a Docker host with synthetic examples. Review external inference and data retention before enabling them.

## Follow-up • Direct file opening
Opening frontend/index.html via file:// skipped the HTTP entry point. Added a local startup hint and a localhost link, updated Windows instructions and rebuilt the frontend. Verified the fallback in source and built HTML with JSDOM under both file and HTTP URLs. All four cases and five component tests passed. The local API reported ready and the browser rendered the live site.

## Dark mode
Changed the page background to pure black and raised surfaces to charcoal. The frontend build, five component tests and Chrome workflow passed. Chrome checked the dark background on the workspace, login and landing pages and verified the original light background after switching themes. Updated the two dark mobile screenshots.

## GitHub release preparation
Prepared main for an initial push. Added Git attributes for cross-platform source files, expanded the private-file exclusions, pinned CI actions to verified release commits and added the Publish walkthrough workflow. Its static build publishes only the tour, four screenshots and a synthetic invoice. See the README for first-time GitHub Pages setup.

Local checks passed for 26 backend tests with 87% coverage, five frontend tests, Vite build, ESLint, Ruff, Compose configuration, both workflows via actionlint and the six-file site at a simulated GitHub Pages address. The staged tree was checked for excluded files, local credential matches, common secret patterns, relative documentation links and the classifier checksum. Hosted workflow runs and public deployment still require a repository and Pages configuration.
