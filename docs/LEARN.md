# Learn DocuMind by following one invoice

Start with [the invoice](samples/invoice.txt). Its total is INR 210. Follow that value through the system. Read each file beside this guide in VS Code. Use Ctrl+F for the function names. The [question bank](INTERVIEW.md) follows the same topics.

## 1. Python, configuration and HTTP

A function is a named operation. A class describes the shape and behaviour of an object. An HTTP request is a message from a browser to a server. A route connects a request method and URL with a Python function. An API is the set of such operations and their data contracts.

Open `backend/app/main.py`. FastAPI creates the HTTP application. The router loop adds the same /api/v1 prefix to each module. Pydantic checks incoming data against annotated types. The OpenAPI description comes from these declarations. FastAPI is convenient because validation and interactive documentation share the declarations. Flask plus separate schemas is another option.

Read `config.py`. A Settings instance reads defaults, .env and process variables. The validator refuses impossible chunk overlap. Local and hosted services can therefore run identical business code with different addresses. If startup fails, check for an empty JWT_SECRET or overlap greater than or equal to the chunk size. See questions 1–12.

**Trace GET /documents/{key}/status in api/documents.py.**

| Expression | Meaning |
|---|---|
| `@router.get(...)` | Registers a read operation. The braces represent a variable part of the URL. |
| `key: str` | FastAPI passes that part of the URL as text. |
| `user: Owner` | Resolve and verify the user before the function runs. |
| `s: DB` | Ask FastAPI for a request-scoped SQLAlchemy session. |
| `owned(s, Doc, key, user)` | Find a row matching both key and owner. |
| `info(...)` | Select the fields permitted in the response. |

## 2. Identity and sessions

A hash is a one-way representation. Argon2 makes repeated password guesses costly. A JWT is signed data carrying a user ID, session ID, version and expiry. The signature establishes integrity. Anyone holding a bearer token can use it while valid, so keep it private. An opaque session cookie could replace the JWT design for a single server.

Read `api/auth.py` in this order.

1. `register` hashes the password before creating the User. The email uniqueness constraint also catches concurrent signups.
2. `create_token` creates a random string. Only its SHA-256 digest is stored in SQL. The randomly generated token already has high entropy. Human passwords require the slower Argon2 hash.
3. `issue` signs an access token and sends the refresh secret in an HttpOnly cookie. Browser JavaScript stores the access token in memory.
4. `current` decodes only the configured signing algorithm, verifies the audience, reads the account and session rows and checks active, epoch and revocation.
5. `consume` performs a conditional UPDATE with RETURNING. The first eligible refresh changes revoked to true and gets the owner ID. A second attempt cannot match that same live row.
6. `revoke` advances the account version and invalidates all outstanding sessions. Password changes and permission updates use it.

A 401 after a role change is expected. Sign in again. A 403 on registration commonly means the page host differs from ORIGIN. A reset-email 503 means SMTP has no host. See questions 13–18.

## 3. SQL, models and migrations

A database row represents one object. A primary key identifies it. A foreign key references another row. A session tracks loaded and changed objects. A transaction commits several related changes or rolls them back. PostgreSQL handles concurrent writes and indexing. The laptop version uses a file-backed SQLite database. SQLAlchemy lets the service use similar Python expressions with both.

Open `db.py` at `owned`. `select(model)` builds a query. `where(model.id == key, model.user_id == user.id)` requires both comparisons. `s.scalar` returns the matching object or None. The function gives the same 404 for missing and inaccessible rows. The API does not disclose whether another account owns an ID.

Alembic keeps schema changes in numbered revisions. `upgrade head` applies pending changes. After a model change run `python -m alembic -c backend/alembic.ini revision --autogenerate -m change` on a development database. Review its upgrade and downgrade before applying them. A missing table usually means you migrated the wrong URL or launched from the wrong directory. See questions 19–24.

## 4. Ingestion and OCR

The original attachment is a sequence of bytes. A filename alone cannot tell you its real format. `services/parser.py` compares allowed extensions with signatures, tries strict UTF-8 decoding for text, checks Word ZIP structure and verifies bounded images. The worker performs deeper parsing. A UUID becomes the storage filename. The original display name stays in SQL.

`extract` opens PDF pages one at a time. Native text goes through whitespace and Unicode normalization. Empty pages and sparse pages containing images can trigger rendering. `ocr` makes a high-contrast image, converts to RGB, passes it to PyMuPDF’s Tesseract engine and reads the resulting searchable page. OCR is optical character recognition, which guesses characters from pixels. Direct Tesseract via pytesseract and layout-specific models are alternatives. For Word we read paragraphs and tables. A DOCX file has no universal printed pagination, so this implementation uses one logical page.

If a scan fails, check TESSDATA_PREFIX, that eng.traineddata exists, OCR preferences and pixel limits. If the document contains handwriting, ask a human to review it. See questions 25–29.

## 5. Worker, Redis and cleanup

Redis is a key-value server. Celery is a task framework that can deliver work via Redis to a separate Python process. A file ID is small enough to send cheaply. The worker loads the original from shared storage. Local mode calls the same processing body from a background task. Alternatives include RQ and a database-backed task queue.

Follow `workers.py` line by line through the critical transitions.

| Expression | What happens |
|---|---|
| `doc.status = "Queued"` | Set an explicit state before dispatch. |
| `s.add(Job(...))` | Append a history event for the UI. |
| `s.commit()` | Make the row visible to another process. |
| `tasks.add_task(dispatch, doc.id)` | Schedule dispatch after sending the response. |
| `process.delay(key)` | Send a Celery message in distributed mode. |
| `update(Doc).where(..., Doc.status == "Queued")` | Attempt to claim a still-queued row. |
| `.values(status="Processing")` | Change the state in the same SQL operation. |
| `.rowcount` | Zero means someone else claimed the work or it was deleted. Return immediately. |
| `s.flush()` | Write pending page records inside the current transaction before inserting their dependent chunks. |
| `s.rollback()` | Undo pending SQL changes after a failure. Record the new job state separately. |

There is a window between committing the queue state and publishing. Recovery dispatches stranded queued records. If deletion loses contact with Qdrant, a Deleting row stays hidden until recovery succeeds. Check broker connectivity, the worker mount and job error class when files stall. See questions 30–34.

## 6. Training, selection and inference

Supervised learning means learning a mapping from labelled examples. Here a label is one of eight categories. Features are numerical inputs. TF-IDF gives more weight to informative terms and less to common terms. Pairs of words let “payment terms” and “payment due” contribute differently.

In `ml/training/train.py`:

1. `dataset()` combines fictional fragments, introduces distracting text, normalizes spaces and removes exact duplicates. Pandas holds one row per example.
2. The first `train_test_split` holds out 40%. The second divides that portion evenly. Stratification maintains label proportions.
3. `make_pipeline` packages TF-IDF and the classifier. When `fit` runs, the transform learns from train_df only.
4. `pipe.predict(valid.text)` applies those learned weights to validation examples. MLflow records the settings and scores.
5. `max(...macro_f1...)` picks the candidate with the best average class F1. Only the winner sees the test set for the final report.
6. `joblib.dump` saves the trained pipeline. Its checksum, version and validation results go into JSON. Matplotlib plots the test confusion matrix.
7. `services/classifier.py` loads the trusted artifact once and ranks model scores with NumPy. A small gap or too little vocabulary evidence leads to Other.

Naive Bayes is a quick baseline based on conditional term likelihoods. Logistic regression learns linear class scores using a probabilistic loss. Linear SVM seeks a separating boundary with a margin. On this corpus SVM had the strongest validation result. Shared fragments make the evaluation easy. A model version error warrants checking scikit-learn 1.8.0, the report and the corresponding joblib file. See questions 35–42.

## 7. Search and RAG

An embedding is a list of numbers representing meaning. MiniLM produces 384 values here. Cosine similarity measures alignment. Two passages can have similar directions even when they use different words. A vector database indexes these numbers and supports metadata constraints. A smaller alternative is direct matrix multiplication over an authorized subset of embeddings.

A page with 1,500 characters and the default chunk settings starts windows at 0, 660 and 1,320. Adjacent windows share 140 characters. A phrase split at character 800 can survive in the second window.

Read `rag/index.py`.

- `stmt` selects completed documents owned by the caller. Comparing sets of IDs rejects the whole request if any selection is inaccessible.
- `scope` creates required user and document conditions for Qdrant. Category is an additional condition when supplied.
- `query_vector` caches only a recent query vector under a key derived from the owner, model and query when Redis is enabled.
- `query_points` requests top candidates. The SQL join then reads authorized chunks and page metadata.
- `lexical` divides the number of shared query terms by the number of query terms. If two of four match, it gives 0.5.
- For cosine 0.8 and coverage 0.5 the hybrid score is `0.65 × 0.8 + 0.35 × 0.5 = 0.695`. This ranking score does not estimate truth.

RAG retrieves evidence before asking a generator for an answer. `rag/answers.py` removes some instruction-like lines, limits context and attaches numeric references. `rag/provider.py` translates requests for Ollama, Gemini or OpenAI. Local mode ranks original sentences. `valid_refs` checks that each claim refers to a supplied source and checks term overlap and numbers. A false statement can still overlap. Read the excerpt.

If search is empty, check status, owner, selected IDs, category and model revision. A provider error warrants checking model identity and local connectivity before changing prompts. See questions 43–50.

## 8. Structured extraction and the client

In `services/fields.py` a label selects the Invoice, Resume, Contract or Generic Pydantic schema. Patterns identify labels, dates, amounts and contact information. Optional generated fields must appear in the source. Fields that fail validation become null during automatic extraction. Explicit edits get a validation error so the user can correct them. Rules are easy to explain but sensitive to layout. A trained entity extractor could help on varied labels.

`api/analysis.py` exports reviewed data as JSON or two-column CSV. Decimal strings avoid binary floating-point changes. CSV cells starting with formula markers receive a protective apostrophe. Empty JSON fields remain null. The chat still reads the original passages.

React components are functions that describe what should be on the screen for a given state. In `frontend/src/api.ts` one shared refresh promise lets concurrent 401 responses wait for a single cookie rotation. TanStack Query caches API results and invalidates them after edits. React Router loads pages on demand. In `pages/chat.tsx` the reader decodes UTF-8, buffers partial SSE frames, splits them at blank lines, appends each delta, and refreshes the conversation after the final event. A component displaying stale values usually needs the right query key or invalidation. See questions 51–54.

## 9. Tests and deployment

Pytest fixtures open disposable data stores. TestClient drives HTTP routes. Vitest checks components, and Playwright exercises a real browser. Docker images package code and dependencies. Compose names the services, mounts persistent data, and orders startup using health checks. GitHub Actions can repeat those commands on a clean runner. A plain virtual environment is easier when developing only the laptop mode.

If the dashboard opens but files remain queued, check worker logs. If /ready fails, inspect database migrations and Qdrant availability. If the browser reports CORS, confirm the configured host, port and protocol exactly. Keep credentials, full request bodies and private documents out of diagnostic reports. See questions 55–60.
