# Backend Improvements — Document Intelligence RAG

**Project:** Document Intelligence RAG  
**Current version:** 0.1.0 — Backend MVP  
**Purpose:** Record backend improvements for future production development (V2).

This document is a development backlog, not a requirement to implement everything immediately. The current backend MVP should remain stable while future improvements are introduced based on actual application needs.

---

## 1. Immediate baseline improvements

These should be addressed before considering the backend baseline finalized.

### 1.1 ChromaDB type safety

**Current issue:**
- Mypy reports type errors in `vector_store_service.py`.
- Embedding types do not match ChromaDB's expected types.
- The `where` filter has an incompatible type.
- Search results contain optional fields that need validation.
- Metadata values require safe type handling.

**Future action:**
- Use the correct ChromaDB-supported embedding and filter types.
- Validate optional query results before accessing them.
- Handle metadata values explicitly instead of relying on unsafe conversions.
- Keep strict type checking enabled; do not suppress errors simply to make mypy pass.

### 1.2 SQLite connection lifecycle

**Current issue:**
- Pytest reports unclosed SQLite connection ResourceWarnings.

**Future action:**
- Review connection creation and closure in `DocumentRepository`.
- Ensure every connection is closed, including when an exception occurs.
- Use context managers or a consistent connection lifecycle.
- Add tests that verify cleanup on successful and failed operations.

### 1.3 Baseline quality verification

Before finalizing the backend baseline, verify:

- Ruff linting passes.
- Ruff formatting checks pass.
- Mypy passes.
- All tests pass.
- ResourceWarnings are resolved.
- No secrets, uploaded PDFs, databases, or generated ChromaDB data are committed.

---

## 2. Retrieval and RAG quality

### 2.1 Retrieval quality evaluation

**Current limitation:**
A similarity threshold alone does not guarantee that a retrieved chunk contains useful evidence.

**Future improvements:**
- Build a small evaluation dataset with representative questions and expected source documents/chunks.
- Measure retrieval precision and recall.
- Evaluate whether the correct source appears in the top-k results.
- Tune the similarity threshold using evaluation results.
- Compare retrieval quality across embedding models.

Ground-truth examples belong in offline evaluation, not in the production request path.

### 2.2 Better chunking

Potential improvements:
- Experiment with token-based chunking instead of word-based chunking.
- Preserve paragraph and section boundaries.
- Consider headings and document structure.
- Avoid splitting useful explanations across unrelated chunks.
- Evaluate different chunk sizes and overlap settings.

### 2.3 Improved retrieval pipeline

Potential future additions:
- Metadata-aware filtering.
- Hybrid retrieval (keyword + semantic search).
- Reranking retrieved chunks.
- Duplicate and near-duplicate chunk handling.
- Configurable retrieval strategies.

Only introduce these when evaluation demonstrates a meaningful benefit.

### 2.4 Citation and grounding quality

Potential improvements:
- Validate citations against the exact context supplied to the model.
- Improve source excerpt generation.
- Detect unsupported claims.
- Evaluate citation correctness, not just citation presence.
- Consider sentence-level or claim-level citation mapping.

---

## 3. Document processing and storage

### 3.1 Document lifecycle

Potential improvements:
- Explicit processing states such as `PENDING`, `PROCESSING`, `COMPLETED`, and `FAILED`.
- Store processing error details safely.
- Support retrying failed processing jobs.
- Make deletion and cleanup more resilient.

### 3.2 Background processing

For larger documents and production workloads:
- Move PDF extraction, chunking, and embedding generation into background jobs.
- Return a processing identifier to the client.
- Provide an endpoint to check processing status.
- Handle retries and failed jobs.
- Avoid blocking API workers during expensive embedding operations.

A dedicated distributed queue is not necessary until the workload requires it.

### 3.3 Storage improvements

Potential improvements:
- Database migrations.
- More robust transaction handling.
- Storage abstraction for local disk and object storage.
- Document retention and cleanup policies.
- Consistency checks between SQLite records, uploaded files, and ChromaDB records.

---

## 4. Generation and model management

Potential improvements:
- Configurable generation parameters.
- Model/provider abstraction.
- Provider timeouts and retry policies.
- Rate-limit handling.
- Better handling of token limits and context-window limits.
- Prompt versioning and prompt regression tests.
- Optional streaming responses.
- Track generation failures and provider availability.

Keep API keys in environment variables or a secrets manager. Never log credentials.

---

## 5. API and application reliability

Potential improvements:
- Consistent API response and error schemas.
- API versioning strategy.
- Request validation and stricter upload limits.
- Pagination for document and chunk listing.
- Idempotency for operations that may be retried.
- Health and readiness checks.
- Graceful application startup and shutdown.
- Dependency and database lifecycle management.

---

## 6. Security and production readiness

Before exposing the application to real users:

- Authentication and authorization.
- Per-user document ownership and access control.
- Rate limiting.
- Secure upload validation.
- File type and file size enforcement.
- Protection against path traversal.
- CORS and trusted-host configuration.
- Secret management.
- Sensitive-data-safe logging.
- Data deletion and retention policies.
- Dependency and vulnerability checks.

Do not assume that a document ID is sufficient authorization to access a document.

---

## 7. Observability and performance

Potential improvements:
- Structured JSON logging.
- Request ID propagation across background jobs.
- Metrics for upload, extraction, embedding, retrieval, and generation.
- Retrieval and generation latency tracking.
- GPU memory and embedding throughput monitoring.
- Error-rate and failure tracking.
- Distributed tracing if the application grows into multiple services.

Continue avoiding logs containing document contents, API keys, or other sensitive data.

---

## 8. Testing and CI/CD

Potential improvements:
- More unit and integration tests.
- Mock external generation providers in routine tests.
- A small, controlled set of live provider smoke tests.
- Retrieval evaluation tests.
- Prompt regression tests.
- Database lifecycle and rollback tests.
- API contract tests.
- GitHub Actions for linting, formatting, type checking, and tests.
- Dependency lockfile verification.
- Coverage reporting for critical backend modules.

Live Gemini calls should not be required for every CI run.

---

## 9. Suggested