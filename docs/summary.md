# Project Summary — Document Intelligence RAG

## Project Information

| Field | Value |
|---|---|
| Project | Document Intelligence RAG |
| Portfolio ID | AI-06 |
| Version | 0.1.0 |
| Difficulty | Medium |
| Status | Initial Full-Stack Application Completed |
| Backend | FastAPI |
| Frontend | Vue 3 + Vite |
| Language | Python 3.14 + TypeScript |

## Project Description

Document Intelligence RAG is a full-stack AI application for searching and asking questions about PDF documents.

It uses local semantic embedding generation and vector similarity search to identify relevant document content. Google Gemini generates answers using the retrieved context, with source citations to help users verify the information.

The application includes a Vue-based frontend for document management, chat, citation inspection, retrieved chunk visibility, and provider/model information.

## Current Architecture

### Backend
- FastAPI for REST API endpoints.
- PyMuPDF for PDF text extraction.
- Sentence Transformers for local embeddings.
- PyTorch for embedding execution and GPU acceleration.
- ChromaDB for persistent vector storage and semantic retrieval.
- SQLite for document metadata and extracted page content.
- Google Gemini for answer generation.
- Pydantic for configuration and data validation.

### Frontend
- Vue 3.
- TypeScript.
- Vite.
- Tailwind CSS v4.
- Document management interface.
- Chat interface.
- Citation and source inspection.
- Retrieved chunk and metadata visibility.
- Provider and model information/settings interface.

## Environment Decisions

- Development environment: WSL 2 Ubuntu.
- Host operating system: Windows 11.
- Python version: 3.14.
- Package and environment management: uv.
- Node.js version: 26.
- Embeddings: Local Sentence Transformers model.
- Embedding execution: GPU acceleration supported, with CPU fallback/configuration.
- LLM generation: Google Gemini API.
- Vector storage: ChromaDB with persistent storage.
- Document metadata: SQLite.
- Version control: Git and GitHub.

## GitHub Workflow

For this medium-sized project:

- GitHub Issues for task tracking.
- Feature branches for development.
- Pull Requests for merging changes.
- GitHub Actions for automated quality checks.
- GitHub Releases for stable versions.

GitHub Projects are intentionally excluded from this project.

## Current Progress

### Completed
- [x] GitHub repository and project structure.
- [x] Backend foundation and API.
- [x] PDF ingestion and extraction.
- [x] Document metadata and page storage.
- [x] Text chunking.
- [x] Local embedding generation.
- [x] ChromaDB integration and semantic retrieval.
- [x] Gemini-powered RAG generation.
- [x] Source citations and grounding controls.
- [x] Backend automated tests.
- [x] Vue frontend.
- [x] Frontend-to-backend API integration.
- [x] Document management interface.
- [x] Chat and source inspection interface.
- [x] Retrieval and generation metadata visibility.
- [x] Initial full-stack application verification.
- [x] Initial application release v0.1.0.

### Pending
- [ ] Add and verify GitHub Actions CI workflow.
- [ ] Resolve remaining SQLite connection lifecycle warnings.
- [ ] Improve retrieval quality through evaluation.
- [ ] Complete production-readiness improvements.

## Important Decisions

1. Python 3.14 remains the backend runtime.
2. Development takes place inside WSL 2.
3. Backend and frontend remain separate projects within the repository.
4. Embeddings are generated locally.
5. GPU acceleration is supported for embedding generation.
6. Gemini handles answer generation.
7. Document citations include page references.
8. The application avoids generating answers when relevant evidence is insufficient.
9. Routine tests mock external generation-provider calls.
10. Production-readiness improvements will be introduced incrementally rather than overengineering the initial application.

## Current Application Scope

The initial application supports:
- PDF upload and document management.
- PDF text extraction and page preservation.
- Text chunking and local embeddings.
- Persistent vector storage and semantic retrieval.
- Document-aware question answering.
- Gemini-powered response generation.
- Source citations and retrieved chunk inspection.
- Retrieval and generation metadata.
- Frontend integration with the FastAPI backend.

## Next Direction

The initial full-stack application is implemented.

The next phase focuses on:
1. GitHub Actions CI for backend and frontend verification.
2. Final engineering cleanup and documentation.
3. Retrieval quality evaluation.
4. Security, reliability, and production-readiness improvements.

The existing v0.1.0 application should remain a stable baseline while future improvements are developed.