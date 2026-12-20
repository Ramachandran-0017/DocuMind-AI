# DocuMind AI | Build plan

Ship a private, multi-user workspace for PDF, Word, text and scans. A signed-in owner can follow processing, inspect a prediction, edit validated fields, export, search and ask questions with evidence. Admins see operational metadata. Measure all reported results. Keep laptop mode usable without credentials.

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

FastAPI validates typed requests and generates OpenAPI. SQLAlchemy shares the schema with SQLite for local tests. Celery moves CPU work away from web requests. Cosine search complements exact terms. Local extractive answers allow an offline demo. External inference is opt-in.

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

- Processing runs from validated upload through queue, text or page OCR, normalization, classification, fields, summary, overlapping chunks, embeddings and index to completion or retry.
- Training runs from labelled synthetic examples through cleaning, deduplication, stratified splitting, TF-IDF pipelines, validation selection and held-out reporting to a versioned joblib artifact.
- Questions pass through ownership checks, filtered hybrid retrieval, context budgeting, grounded response generation, citation checks, streaming and persistence.

## Roadmap and layout
1. Set up Python and test parsers in backend/app/services.
2. Add backend/app models, auth, API, private storage and backend/alembic.
3. Train and compare three classifiers under ml/{datasets,training,notebooks,models}.
4. Build backend/app/rag and ml/evaluation with evidence checks.
5. Integrate workers, structured extraction and operational analytics.
6. Build responsive frontend/src pages and shared components.
7. Exercise backend/tests, frontend tests and end-to-end flows.
8. Package Docker Compose, .github/workflows, scripts, docs and interview materials.

Use Windows PowerShell, Git, Python 3.11, Node 22.12+ or 24, npm and Tesseract with English data. Docker Compose v2 supplies the full service stack. VS Code and Ollama are optional.
