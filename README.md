# DocuMind AI

**[Open the live workspace](https://ramachandran-0017.github.io/DocuMind-AI/)** · Create an account to save documents, search and ask questions with citations. The free server can take a moment to wake up. For private, on-device reading, use the [account-free reader](https://ramachandran-0017.github.io/DocuMind-AI/local.html).

**Search scans and office files, review structured records, and trace an answer to its page.** A Python and TypeScript portfolio project for document processing, supervised learning and retrieval-augmented generation (RAG).

A finance team may need both an exact invoice number and an answer to “when do we have to pay?” This project keeps the original file, searchable passages, corrected fields and conversation evidence separate. Each can be inspected independently. The default workflow runs on a CPU without an LLM account.

[Windows setup](#windows-quick-start) · [GitHub Pages](#github-pages-workspace) · [Code walkthrough](docs/LEARN.md) · [API](docs/API.md) · [Architecture decision](docs/ADR-001.md) · [Interview guide](docs/INTERVIEW.md) · [Build record](PROJECT_STATUS.md)

![Workspace showing the three synthetic files used in the Chrome test](docs/screens/dashboard.png)

## What works

- Register, sign in, rotate sessions, change credentials and manage processing preferences. Administrators can suspend users, change roles and inspect service health and operational events.
- Drop PDF, DOCX, UTF-8 TXT, PNG and JPEG files. Review text and OCR, classification margin, summary, processing history, related documents and the original. Retry failures, filter, rename, download or delete.
- Review invoices and line items, résumés, contracts and generic fields. Save corrections before CSV or JSON export. Unavailable values are null.
- Compare keyword, semantic and hybrid search. Chat across all completed documents or choose a subset. Inspect numbered excerpts, jump to text pages, copy, regenerate and delete conversations.
- Inspect real upload activity and usage, model comparison, held-out metrics, confusion matrix and version history. Light and dark themes persist in the browser.

![Evidence in the chat](docs/screens/chat.png)

[Public page](docs/screens/landing.png) · [Phone layout](docs/screens/phone.png) · [Dark library](docs/screens/library-mobile.png) · [Mobile model analytics](docs/screens/analytics-mobile.png). These are screenshots from a test account with synthetic files. No sample data is seeded in a new account.

## Windows quick start

**Open [http://localhost:5173](http://localhost:5173) in your browser.** Opening frontend/index.html directly skips the web server that supplies the React app and API. If the address is unreachable, follow the launch steps below.

Use Python 3.11 x64 with the Windows py launcher, Node 24 with npm and PowerShell. Git and VS Code are useful. Extract the repository to a short path such as `C:\src\DocuMind-AI`. Open PowerShell there.

```powershell
.\scripts\launch.ps1 -Setup
```

The script creates a private virtual environment and random local credentials, downloads checksummed English OCR data, installs dependencies, builds React, downloads the pinned MiniLM model, migrates SQLite and starts a loopback server. First setup needs internet and several GB of free disk for Python, CPU inference and build dependencies. The first inference can be slow. Open [DocuMind](http://localhost:5173), create an account, and upload the three files under `docs/samples`. Ask “What is the total amount on the invoice?” and open the citation for INR 210. Stop with Ctrl+C. Run `.\scripts\launch.ps1` on later starts. Use `-Setup` after dependency or frontend changes.

### Manual PowerShell setup and live editing

Run from the repository root. No separate Tesseract executable is needed for the PyMuPDF OCR path.

```powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r backend/dev.txt -r backend/semantic.txt
& $py scripts/init_env.py
. .\scripts\ocr.ps1
$env:HF_HOME = Join-Path (Get-Location) ".runtime\hf"
$env:PYTHONPATH = "backend;."
& $py -m alembic -c backend/alembic.ini upgrade head
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal at the same root run `npm.cmd --prefix frontend ci` and `npm.cmd --prefix frontend run dev`. Open http://localhost:5173 using the exact host configured in ORIGIN. Vite proxies /api to port 8000. Swagger is on the API server at /docs. Do not run the single-process launcher at the same time. The embedded Qdrant folder permits one process. To promote your own registered account, run `& $py scripts/admin.py your-email@example.org` from a configured terminal, then sign in again.

### Configuration

`scripts/init_env.py` creates .env only when absent. The file contains secrets. Keep it out of Git. Set values in [.env.example](.env.example) via your private .env or process environment, then restart API and workers.

| Setting | Purpose |
|---|---|
| JWT_SECRET, POSTGRES_PASSWORD | Generated locally. Use distinct high-entropy values and a URL-safe DB password. Changing the Compose value does not rotate a running database password. |
| ORIGIN, SECURE_COOKIE | Exact browser origin and HTTPS-only refresh cookie. For TLS set true. COMPOSE_ORIGIN overrides ORIGIN in containers. |
| DATABASE_URL | Defaults to SQLite. For PostgreSQL use `postgresql+psycopg://USER:PASSWORD@HOST:5432/DB` and apply migrations there. |
| REDIS_URL, QDRANT_URL | Empty means in-process tasks and persistent embedded Qdrant. Use both service URLs for distributed workers. |
| DATA_DIR, MODEL_DIR | Private originals and trusted classifier artifacts. Keep files on a shared mount across workers. |
| EMBEDDING_MODEL, EMBEDDING_REVISION | CPU MiniLM and its pinned Hugging Face revision. Changing either creates a separate collection. Rebuild the index before switching a populated system. |
| PROVIDER, LLM_MODEL | Default `extractive` selects sentences and needs no API. For `ollama` set the exact locally installed model name and OLLAMA_URL. For `gemini` or `openai` set an enabled model ID and GEMINI_API_KEY or OPENAI_API_KEY. |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM | Password reset via authenticated STARTTLS. The endpoint returns 503 when no SMTP host is set. |
| MAX_BYTES, MAX_PAGES, CHUNK_SIZE, OVERLAP, CONTEXT_CHARS | Defaults are 15,000,000 bytes, 100 PDF pages, 800 characters, 140 characters and 6,000 source characters. Keep overlap smaller than the chunk. |

For a disconnected demo after caching MiniLM, set `$env:HF_HUB_OFFLINE="1"`. The `lexical` encoder is for tests and explicitly skips neural inference. Configuring an external provider transmits document content for summaries, extraction and answers and can incur charges. Review data permissions first. In Docker Desktop use `http://host.docker.internal:11434` for a reachable Ollama host.

## GitHub Pages workspace

The main Pages link opens the [hosted React and FastAPI app](https://documind-ai-kohl.vercel.app/). The hosted demo uses Vercel Hobby and Supabase Free. Accounts, extracted text and search vectors live in PostgreSQL with pgvector. Uploaded files use private Supabase Storage. Uploads are limited to 4 MB and 15 PDF pages. Answers use extractive retrieval with citations. See the [deployment notes](deploy/README.md). Please use sample documents. Email password recovery is disabled.

The [browser workspace](https://ramachandran-0017.github.io/DocuMind-AI/local.html) reads PDF, DOCX, TXT, JPG and PNG files in the current tab. It uses PDF.js, local English OCR, labeled field extraction and keyword-ranked excerpts with links to the source text. Refreshing clears uploaded files. Export JSON to keep the extracted text. Uploads are limited to 15 MB each, 80 PDF pages and one million extracted characters. OCR can make mistakes.

The full application described above provides accounts, persistent storage, embeddings and generative answers. It requires a separate backend deployment.

Pages publishes the root of main. To rebuild, use Node 24 and run `cd browser`, `npm ci`, then `node build.mjs`. Commit the browser sources and generated workspace assets together. From the repository root, run `python scripts/build_pages.py` with a fresh _site directory followed by `python -m http.server 8182 --directory _site --bind 127.0.0.1`.

## Single-container hosting

The root Dockerfile combines React and FastAPI on one domain. Set an HTTPS origin in `ORIGIN` or generate a Railway domain. Attach a persistent volume at `/data` before accepting registrations. It holds SQLite, uploads, embedded Qdrant vectors and the signing key. Use a fresh volume and one replica.

This profile uses quantized MiniLM, local classification, English OCR and extractive answers with citations. No paid model API is required. The defaults are 5 MB and 15 PDF pages per file. Scans and simultaneous requests may exceed a small host's limits. Use synthetic documents for public demos. SMTP and external generation are disabled by default. Check `/api/v1/ready` and test registration and uploads before switching public links.

## Docker deployment

Install Docker Engine with Compose v2 or newer on a Linux host, or Docker Desktop with Linux containers. In PowerShell from the root run the following.

```powershell
py -3.11 scripts/init_env.py
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
docker compose logs --tail 40 worker
```

Open http://localhost:8080. Only Nginx publishes a loopback port. The API migrates PostgreSQL before the worker starts. The single Celery worker runs the periodic recovery scheduler. Keep one scheduler if scaling workers. Named volumes persist originals, models downloaded at runtime, database, vectors and Redis data. `docker compose down` stops the stack while keeping named volumes. For live backend reload and Swagger on localhost:8000, use `docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`. Restart the worker after Python edits. With a clean local test stack run `python scripts/smoke.py` from an environment with HTTPX. It registers and removes its own synthetic account.

For a hosted deployment, put a TLS reverse proxy in front of loopback, set COMPOSE_ORIGIN to the HTTPS domain, set SECURE_COOKIE=true, configure trusted proxy handling and use a secret manager. Back up database, vectors and files together. Restore and test them in isolation. Use dedicated service accounts, private networking, disk quotas and isolated, resource-limited workers. Match Nginx body limits with MAX_BYTES. This deployment definition has been validated with Compose config. Image builds and service startup still require validation on a Docker engine.

## Architecture

```mermaid
flowchart LR
 Browser[React + TypeScript] --> API[FastAPI /api/v1]
 API --> DB[(PostgreSQL)]
 API --> R[Redis queue and cache] --> W[Celery worker]
 W --> DB
 API <--> F[Private files] <--> W
 W --> V[(Qdrant)] --> API
 API --> L[Local extraction or configurable LLM]
 W --> L
```

FastAPI and Pydantic define the REST boundary. Blocking operations run in synchronous routes off the ASGI event loop or in the worker. SQLAlchemy 2 and Alembic own relational state. PostgreSQL is the service database. SQLite supports a single-machine demonstration. Redis carries Celery jobs, rate counters and short-lived per-owner query embeddings. Qdrant indexes cosine vectors. React, TypeScript, Vite, Tailwind, a Radix-based button using the shadcn/ui pattern, Lucide, Framer Motion, React Router, TanStack Query and Recharts provide the client.

### Document processing

```mermaid
flowchart LR
 Check[Size, signature and name] --> Save[UUID file + SQL row]
 Save --> Queue[Queue document ID] --> Claim[Atomic worker claim]
 Claim --> Read[Native text or page OCR] --> ML[TF-IDF classifier]
 ML --> Extract[Summary and typed fields]
 Extract --> Chunks[Overlapping page chunks] --> V[MiniLM + Qdrant]
 V --> Commit[Commit SQL and mark complete] --> UI[Client polling]
 Claim -. errors .-> Retry[Retry transient failures or expose failed job]
```

### Retrieval and generation

```mermaid
flowchart LR
 Ask[Question + selected IDs] --> Gate[Validate ownership in SQL]
 Gate --> Vector[MiniLM cosine with owner and ID filters]
 Gate --> Terms[SQL shortlist and keyword coverage]
 Vector --> Rank[Rank, recheck SQL and bound context]
 Terms --> Rank
 Rank --> Answer[Source quotes or configured generator]
 Answer --> Verify[Validate numbered evidence] --> History[Save messages, citations and usage]
 History --> SSE[Stream checked answer via SSE]
```

### Database

```mermaid
erDiagram
 users ||--o{ refresh_tokens : rotates
 users ||--o{ documents : owns
 users ||--o{ conversations : owns
 users ||--o{ ai_usage_logs : consumes
 users ||--o{ audit_logs : triggers
 documents ||--o{ document_pages : contains
 document_pages ||--o{ document_chunks : segments
 documents ||--o{ document_processing_jobs : tracks
 documents ||--o| document_classifications : receives
 ml_model_versions ||--o{ document_classifications : predicts
 documents ||--o| extracted_data : yields
 conversations ||--o{ messages : orders
 messages ||--o{ message_citations : references
 document_chunks ||--o{ message_citations : supports
```

One document has many pages and each page has many chunks. A prediction pins the version used. The fields table holds a typed JSON record for the predicted category. One conversation contains ordered messages. Each citation binds an assistant message to a real chunk. A deleted document cascades through pages, chunks and citation records. Historical answer text can still quote deleted content. Delete affected conversations separately. User deletion also removes that user's conversations. Refresh and reset rows hold only token digests.

### Repository

```text
backend/app/       API routers, config, SQL, parsers, inference, RAG and worker
backend/alembic/   Migration environment and versioned schema
backend/tests/     Parsers, auth, data isolation, ML and pipeline tests
frontend/src/      Application shell, pages, components and API client
frontend/e2e/      Playwright workflow
ml/                Synthetic data, notebook, training, models and evaluation
scripts/           Windows bootstrap, local serving and smoke checks
docs/              Guides, API schema, screenshots and synthetic demo files
.github/workflows/ Validation, dependency audits and Compose smoke job
```

## Measured results

Training generated 360 synthetic English examples, removed exact duplicates, split 216/72/72 with stratification, and fit the vectorizer inside each training pipeline. Validation macro F1 selected the best of nine parameter combinations from multinomial Naive Bayes, logistic regression and linear SVM. The selected Linear SVM used C=1. On 72 held-out samples it got 70 correct, **97.22% accuracy**, 97.36% macro precision, 97.22% macro recall, 97.22% macro F1 and 97.22% weighted F1. The top-two score gap is a margin. It is not a probability. Shared phrases and short artificial documents make these numbers optimistic.

[Metrics and validation trials](ml/models/current.json) · [Confusion matrix](ml/models/confusion.png) · [Data card](ml/datasets/README.md) · [Experiment notebook](ml/notebooks/Explore.ipynb)

| Mode | Recall@3 | MRR@3 | Expected answer in first cited claim | First citation correct | Quotes present |
|---|---:|---:|---:|---:|---:|
| Keyword | 0.75 | 0.75 | 6/8 | 6/8 | 6/8 |
| Semantic | 1.00 | 1.00 | 8/8 | 8/8 | 8/8 |
| Hybrid | 1.00 | 1.00 | 8/8 | 8/8 | 8/8 |

[Eight synthetic questions](ml/evaluation/questions.json) include paraphrases. One unrelated question was declined. [Recorded results and timings](ml/evaluation/results.json) used CPU MiniLM, embedded Qdrant and extractive replies. Quote presence is a mechanical groundedness proxy. These data do not assess LLM factuality, adversarial robustness or production speed.

### Reproduce and test

Stop the development servers before browser tests. Use the repository root with the launcher environment installed.

```powershell
$env:PATH = "$PWD\.venv\Scripts;" + $env:PATH
$env:PYTHONPATH = "backend;."
$env:HF_HOME = Join-Path (Get-Location) ".runtime\hf"
. .\scripts\ocr.ps1
python -m pip install -r ml/requirements.txt
python ml/training/train.py
python ml/evaluation/evaluate.py
python -m pytest -q --cov=app
python -m ruff check backend ml scripts
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run e2e
```

MLflow logs experiments to .runtime/experiments.db unless MLFLOW_TRACKING_URI is supplied. Use `--no-track` to skip MLflow. Training writes a new time-stamped joblib file and replaces current.json. Restart processes to load it. Evaluation rewrites results.json. For the notebook choose a Python kernel with the training dependencies and Jupyter installed.

The suite defaults to temporary SQLite with a fast test encoder. PostgreSQL tests require an **empty disposable database named documind_test** in TEST_DATABASE_URL. The tests drop their own application tables. Playwright uses installed Chrome, a temporary database and real embeddings. It writes screenshots to docs/screens. [API examples and Swagger](docs/API.md) describe the HTTP contract.

## Verification and limits

26 backend tests passed on each of SQLite and PostgreSQL 17, with 87% backend statement coverage. Five component tests passed. The Chrome journey passed at desktop and phone widths. Ruff, TypeScript, ESLint, the Vite production build, package audits and Compose configuration checks ran locally. A separate Qdrant 1.20.3 server passed filtered lookup, rename and deletion tests. See [PROJECT_STATUS.md](PROJECT_STATUS.md) for outstanding validation.

- Local extraction uses English patterns, exact labels and simple line layouts. Missing or malformed values remain null. DOCX and TXT use one logical page. Word preview shows extracted text. Embedded scans in DOCX, handwriting and complex multi-column tables need further work.
- The default answers quote ranked sentences. Optional generators have reference and number checks, which cannot prove entailment. SSE delivery begins after validation. The system filters common injection phrases but cannot guarantee removal of adversarial instructions.
- Single-process jobs have no hard process isolation. Add sandboxed parsers, antivirus, per-user resource quotas, stronger session abuse monitoring, secure log sinks, field provenance and retention controls before public use. Rates behind a shared proxy need trusted client-IP configuration. SQL keyword ranking can be expensive on large libraries.
- Docker engine startup, live Redis/Celery, SMTP delivery, live provider calls, hosted GitHub Actions and real-world quality remain unverified. Next priorities are integration runs on Linux, larger template-disjoint evaluations, reindex tooling and a richer layout parser.

The [MIT license](LICENSE) covers original project code. Review separately distributed dependencies, especially PyMuPDF, model weights and OCR data, before redistribution. No third-party model weights or credentials are bundled in the source ZIP.
