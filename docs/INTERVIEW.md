# 60 DocuMind interview questions and answers

Practice by answering aloud before reading each explanation. Use the [code walkthrough](LEARN.md) to point to the implementation.

## Python

**1. Why use type hints?**

They describe expected inputs and outputs. FastAPI and Pydantic also use them to parse requests and build docs.

**2. What does a context manager do?**

It arranges cleanup even when an exception occurs. Opening a file with a with block closes its handle on exit.

**3. Why is a generator useful for chunks?**

It yields one start position and text window at a time. The worker can iterate without requiring the chunker to build a separate list.

**4. When is a set better than a list?**

Use a set to compare membership or count distinct query terms. Use a list for ordered messages and repeated words.

**5. What is cached by lru_cache?**

The classifier pipeline, embedding encoder and Qdrant client are reusable per process. They must be reloaded after an artifact change.

**6. Why are Decimal amounts useful?**

Base-ten values such as 0.10 remain exact. The JSON output represents them as strings to preserve precision.

## FastAPI and REST

**7. What is ASGI?**

It is the interface that connects an asynchronous Python server such as Uvicorn with an application such as FastAPI.

**8. How does a dependency work?**

FastAPI calls a declared function to produce a value. Owner supplies the authenticated user and DB supplies the SQL session.

**9. Why use regular def routes?**

The code uses synchronous SQL, filesystem and model clients. FastAPI runs synchronous handlers in a thread pool. OCR belongs in background work.

**10. Why return 202 on upload?**

The server accepted and recorded work. Classification and indexing can finish later or fail.

**11. How do you report invalid inputs?**

Pydantic rejects malformed bodies. The custom handler returns 422 and field names while omitting the submitted values.

**12. Why version the API?**

A stable prefix leaves room for incompatible changes in a future version while the existing frontend continues using v1.

## Authentication and isolation

**13. How does Argon2 protect passwords?**

It uses a salt and substantial computation and memory to make repeated guessing expensive. Only the encoded hash is stored.

**14. What does a JWT signature guarantee?**

It lets the verifier detect changes to a signed token. Payload data remain readable, so the token must contain no secrets.

**15. How does refresh rotation handle concurrent requests?**

A conditional update consumes an unexpired unused row only once. The browser also shares an in-flight refresh promise.

**16. How does logout invalidate a signed access token?**

The access token contains a session ID. Each protected request checks that the corresponding database row remains live.

**17. Why return 404 for another user’s document?**

The caller cannot distinguish an inaccessible row from a missing one. The ownership predicate is applied before returning any document data.

**18. What is the difference between CORS and authorization?**

CORS governs browser access across origins. The API still verifies credentials and row ownership for every client.

## SQL and storage

**19. Why normalize pages and chunks?**

Pages hold the complete extracted text and OCR flag. Chunks hold overlapping retrieval windows and point back to the page used in citations.

**20. What makes a key foreign?**

It points to the primary key of a related table. For example, document_pages.doc_id references documents.id.

**21. How do flush and commit differ?**

Flush sends pending changes to the database within the transaction. Commit makes the transaction durable and visible to other sessions.

**22. Which indexes help the library?**

Indexes on owner, status, category and creation time support common access patterns. Check query plans before adding composite indexes.

**23. How do SQL parameters reduce injection risk?**

SQLAlchemy binds values separately from query syntax. Sort fields are chosen from a fixed mapping.

**24. Why use Alembic?**

A versioned migration documents how schema changes happen. Running upgrade head brings a database to the latest revision.

## Document processing

**25. Why inspect signatures?**

A filename can be mislabeled. Checking headers, image decoding and ZIP entries catches many mismatches before storage.

**26. How is OCR selected?**

Read a PDF text layer first. Empty pages or sparse pages with images can trigger rendering. Standalone images need OCR when enabled.

**27. What limits resource use?**

The application bounds bytes, page count, decoded pixels, ZIP expansion and extracted characters. Celery adds time limits in the distributed setup.

**28. Why are Word page numbers approximate?**

Word pagination depends on the renderer, fonts and page layout. Here Word paragraphs and table cells share one logical page.

**29. What happens after a malformed upload?**

Early validation returns an HTTP error. Deeper failures create a failed processing event with a safe message and retry option.

## Redis and Celery

**30. What is a broker?**

It holds task messages between a publisher and consumers. Redis passes a document ID to the Celery worker.

**31. What does idempotent mean?**

Repeating an operation has the same intended result. A conditional claim makes a repeated delivery of a completed document a no-op.

**32. What if the broker goes down after SQL commit?**

The document can remain Queued. Scheduled recovery scans such records and publishes again once dependencies return.

**33. Where is caching useful?**

Repeated questions from one owner can reuse a query embedding for 120 seconds. The cache key includes the model collection and owner.

**34. Why is deletion multi-step?**

SQL cannot atomically remove filesystem bytes and Qdrant points. Marking the record Deleting hides it while cleanup removes the dependent data.

## Machine learning

**35. What is TF-IDF?**

It combines a term’s frequency in one text with how uncommon that term is across training texts.

**36. Why split before fitting the vectorizer?**

Fitting on test texts leaks their vocabulary and document frequencies into training. A pipeline trains the vectorizer only on the training subset.

**37. How does stratification help?**

It preserves class proportions across partitions, which makes minority classes less likely to disappear from a split.

**38. Why compare three algorithms?**

Naive Bayes is a quick baseline. Logistic regression and linear SVM learn different objectives. Validation data determine the choice.

**39. What is C in a linear SVM?**

It controls how heavily classification errors are penalized against regularization. Larger values can fit training labels more closely.

**40. Why report macro F1?**

It gives each class equal weight. Weighted F1 gives classes influence proportional to their support. Accuracy counts all correct predictions.

**41. How should I read a confusion matrix?**

Rows are true labels and columns are predicted labels. Diagonal cells count correct decisions. Off-diagonal cells identify confusions.

**42. How reliable is the reported 97.22%?**

It represents 70 correct out of 72 synthetic examples. Shared phrases make this easier than deployment. Hold out vendors and document templates for a stronger test.

## Generative AI and retrieval

**43. What is RAG?**

Retrieval-augmented generation retrieves relevant evidence at request time and provides it to the generator as context.

**44. Why choose sentence embeddings?**

They can match related ideas expressed with different words. A search for time off may find a passage about parental leave.

**45. How is cosine similarity calculated?**

Divide the vectors’ dot product by the product of their lengths. For unit-length embeddings this equals the dot product.

**46. Why combine lexical and semantic retrieval?**

Exact terms help identifiers and amounts. Semantic matches help paraphrases. Hybrid mode weights cosine by 0.65 and query coverage by 0.35.

**47. How do you prevent cross-account retrieval?**

Validate requested documents in SQL, filter Qdrant by owner and document IDs, and fetch the returned chunks through another owner-scoped SQL query.

**48. How are prompt injections handled?**

The system treats documents as evidence, removes some suspicious lines, limits context, gives no tool access and checks generated references. These controls are imperfect.

**49. How are incorrect citations rejected?**

Generated claim lines require numbered sources within the retrieved set. The verifier also checks shared terms and numeric values. This is weaker than entailment testing.

**50. What do Recall@3 and MRR@3 measure?**

Recall here counts questions whose expected passage is in the top three. MRR averages reciprocal first-match rank with zero when absent. Rank two contributes 0.5.

## UI, structured extraction and browser behaviour

**51. Why use Pydantic again after inference?**

Model replies can have invalid types and unsupported values. Typed schemas enforce dates, amount constraints and field names before saving.

**52. How are missing data represented?**

Automatic extraction sets absent fields to null. In the editor an empty control maps to null and CSV uses an empty value.

**53. How does SSE work here?**

A POST returns text/event-stream. The browser decodes chunks and processes frames separated by blank lines. The server validates the full response before streaming.

**54. How do edits appear elsewhere?**

Successful mutations invalidate TanStack Query data. Active views refetch and display fresh server values. The original text remains unchanged.

## Testing, Docker and deployment

**55. What distinguishes unit and integration tests?**

A unit test checks a focused rule such as parsing a date. An integration test runs an HTTP upload through persistence, processing and retrieval.

**56. Why mock an LLM?**

A controlled response lets the test exercise invalid citations, token counts and error behaviour without cost or variable outputs.

**57. What does statement coverage tell us?**

It reports how much instrumented code executed. It cannot establish correctness for every input or untested service.

**58. How do images, containers and volumes differ?**

An image packages files and dependencies. A container is a running instance. Volumes preserve data independently of that instance.

**59. What is readiness versus liveness?**

Liveness checks whether the API responds. Readiness checks configured dependencies. A synthetic upload separately verifies the path through a worker.

**60. What would you improve before public deployment?**

Validate Docker and provider paths, isolate parsers, lock down service networks, add secret rotation and quotas, test restores, and evaluate diverse licensed data.
