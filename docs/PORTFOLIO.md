# Portfolio and demo kit

## Project title
**DocuMind AI — Intelligent Document Processing and Evidence-Based Search**

## ATS description
Built a Python and React document intelligence platform with FastAPI, SQLAlchemy, PostgreSQL, scikit-learn, OCR and retrieval-augmented generation. Implemented multi-user document ingestion, supervised classification, structured extraction and hybrid search with page-level citations.

## Résumé bullets
- Built a versioned FastAPI service with Argon2 password hashing, rotating JWT-based sessions, role checks and document-level authorization.
- Implemented page-aware PDF parsing, Tesseract OCR, DOCX and image ingestion, background processing and editable CSV/JSON extraction.
- Compared nine TF-IDF classifier configurations across eight synthetic categories. The selected linear SVM achieved 97.22% accuracy on 72 held-out synthetic examples.
- Indexed MiniLM embeddings in Qdrant and combined cosine similarity with keyword coverage. Hybrid search retrieved the expected passage in the top three for 8 of 8 synthetic questions.
- Tested the backend on SQLite and PostgreSQL with 26 passing tests and 87% statement coverage, plus React component and Chrome workflow tests.

## GitHub description
Document intelligence in Python and React with OCR, supervised classification, editable extraction, MiniLM hybrid search, Qdrant citations and configurable AI providers.

## LinkedIn project description
I built DocuMind AI to explore how software can turn a scanned document into a verifiable answer. I trained and compared three families of text classifiers, indexed page-level passages, and added a workspace where someone can check citations and correct structured values. The most useful lesson was evaluation design. Rewording literal questions exposed cases where keyword search missed the right source. The repository includes synthetic examples, reproducible metrics and a Windows setup.

## Three-minute demonstration
1. Register a fresh account. Show empty analytics. Upload the three files in docs/samples together.
2. Open invoice.txt. Point out the processing history, classification margin and source text. Correct the vendor, save, then export JSON. Explain why a reviewed field does not change the original evidence.
3. Ask “What is the total amount on the invoice?” Open the INR 210 citation and navigate to its page. Select the policy alone and ask about parental leave.
4. Compare “staff holidays” in keyword and hybrid search. Show the confusion matrix and explain the dataset limitation.
5. Switch the theme, show provider status and sign out. If asked about production, identify the untested container and external delivery paths.

## Two-minute explanation

I built DocuMind AI because finding an answer in a folder of scanned files involves several separate problems. First I need to read each file. Then I need to recognize what kind of document it is, find relevant passages, and give the user a way to check an answer.

I used FastAPI and SQLAlchemy for the API and data layer, with React and TypeScript for the interface. An upload gets an internal ID, an owner and a processing history. A worker reads native PDF text where possible and uses Tesseract on scanned pages. The laptop version runs the same processing function in the background. I also wrote a Celery and Redis configuration for a distributed deployment.

For classification I built a synthetic dataset with eight categories. I compared Naive Bayes, logistic regression and a linear support vector machine. I fit TF-IDF on training text only and selected the configuration using validation macro F1. The SVM got 70 out of 72 synthetic test examples right. I would need independent real documents to estimate production accuracy.

For search, I split each page into overlapping passages, encoded them with MiniLM and stored them in Qdrant. I combine vector similarity with a keyword signal and restrict both to the current user. The default answer quotes source sentences. Optional AI providers can generate an answer using the retrieved context. The interface lets users open the exact excerpt and correct extracted fields before exporting.

I tested the same backend on PostgreSQL and SQLite. I also ran a real Chrome journey. My next priorities are a full Docker integration run and independent evaluation on more varied layouts.

## Five-minute technical explanation

**Minute 1 · Starting with the data boundary.** A document has an owner, a display name, a storage key, a processing state and derived records. I chose SQL because I need both relationships and transactions. The original file stays on private disk under a UUID. The display name is never used to choose a filesystem path. Pages belong to a document, chunks belong to a page, and citations point to chunks. That chain gives me a route from a sentence on the screen back to a document that the signed-in user owns. The frontend sends a short-lived access token from memory. A refresh cookie can renew it. The server stores the refresh digest and checks session revocation when authorizing requests.

**Minute 2 · Moving work outside the upload request.** After validation the API persists metadata and queues the ID. The processor claims the queued record with a conditional update. Two deliveries of the same job should not create two sets of pages. The processor handles text files and Word paragraphs and tables, then handles PDF pages individually. Reading existing text preserves fidelity. For a scan, I render a bounded image and use the OCR engine. An early test showed that grayscale scans could produce empty output. Converting back to RGB after contrast normalization fixed the test images. The history table records state changes. Failed files can be retried. A cleanup task handles deletions that could not finish immediately.

**Minute 3 · Supervised classification and extraction.** I wanted a prediction I could reproduce and evaluate. The training script combines hand-written English fragments with synthetic noise. It removes duplicate examples and makes stratified training, validation and test subsets. Each candidate contains its own TF-IDF transform. This ensures that vocabulary and inverse document frequencies are learned inside training. I compared nine configurations and selected linear SVM using macro F1. I display its decision margin because raw SVM scores are not probabilities. A weak or out-of-vocabulary input can fall back to Other. The category selects a Pydantic schema. Labels, patterns and optional source-checked generated fields populate the record. I keep missing values null and preserve the original for audit.

**Minute 4 · Retrieval and grounding.** Page boundaries are important when reviewers need evidence. The chunker overlaps adjacent windows without mixing pages. A CPU sentence transformer maps each window into a vector. Qdrant stores the owner, document and passage identifiers and page metadata. At question time I check the requested IDs against SQL before I ask Qdrant. I apply the same constraints during vector lookup and recheck candidate IDs against SQL. I combine cosine similarity and query-term coverage. This supports paraphrases and exact identifiers. I trim source content to the context limit and treat document instructions as untrusted text. In extractive mode I quote sentences. For generated answers I check source numbers and matching terms and numbers. A valid source number alone cannot establish that the claim is true. That is why I expose the excerpt and retain an unknown-answer path.

**Minute 5 · Evidence and trade-offs.** On the tiny eight-question evaluation, semantic and hybrid retrieval returned the expected first passage every time. Keyword search returned six. These are smoke checks, and my next dataset would include genuinely confusing distractors, conflicting evidence and held-out vendors. Backend tests cover authentication, references, OCR, invalid uploads, exports and cross-user isolation on two databases. I also used Chrome to exercise the interface with a new account and three synthetic files. The networked Qdrant check used two distinct owner IDs. Docker Compose configuration validation succeeded, but the full distributed stack still needs an engine run. I would add worker isolation, provider-specific quality evaluation, service tracing with redaction, recovery drills and workload tests before considering public deployment.
