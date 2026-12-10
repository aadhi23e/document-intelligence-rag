# Project Plan — Document Intelligence RAG

## 1. Project Objective

Build a full-stack Retrieval-Augmented Generation (RAG) application that enables users to upload PDF documents, retrieve relevant information, and ask questions with evidence-based answers and source citations.

## 2. Problem Statement

Searching large collections of PDF documents manually is inefficient.

Traditional keyword search may fail to identify relevant information when users phrase their questions differently from the original document.

This project uses semantic search and LLM-based generation to improve document discovery and question answering.

## 3. Technology Stack

### Backend
- Python 3.14
- FastAPI
- PyMuPDF
- Sentence Transformers
- PyTorch
- ChromaDB
- SQLite
- Google Gemini API
- Pydantic

### Frontend
- Vue 3
- TypeScript
- Vite
- Tailwind CSS v4

### Testing and Engineering
- Pytest
- Ruff
- MyPy
- uv
- npm
- Git
- GitHub Issues
- Git branches
- Pull Requests
- GitHub Actions
- GitHub Releases

## 4. System Architecture

### Document Ingestion Pipeline

1. Receive PDF upload.
2. Validate the document.
3. Extract text and preserve page metadata.
4. Split extracted text into manageable chunks.
5. Generate embeddings locally using Sentence Transformers.
6. Store document chunks and vectors in ChromaDB.
7. Persist document metadata and extracted page content in SQLite.

### Retrieval and Generation Pipeline

1. Receive a user question.
2. Generate the question embedding.
3. Search ChromaDB.
4. Retrieve relevant document chunks.
5. Apply relevance filtering.
6. Construct an LLM prompt using retrieved context.
7. Generate an answer using Google Gemini.
8. Validate source citations.
9. Return the answer, citations, source information, and execution metadata.

### Frontend Application Flow

1. Upload and manage PDF documents.
2. View uploaded document information.
3. Select a document for focused retrieval when required.
4. Submit questions through the chat interface.
5. Display generated answers and citations.
6. Inspect source excerpts, retrieved chunk information, and metadata.
7. View configured provider and model information.

## 5. Development Milestones

### Milestone 1 — Project Setup
- [x] Create GitHub repository.
- [x] Configure local Git environment.
- [x] Create project directory structure.
- [x] Create project documentation.
- [x] Configure development tools.
- [x] Establish backend and frontend project structure.

### Milestone 2 — Backend Foundation
- [x] Configure Python environment.
- [x] Install dependencies.
- [x] Initialize FastAPI.
- [x] Configure application settings.
- [x] Implement health endpoint.
- [x] Configure API routing.
- [x] Implement structured logging and request IDs.
- [x] Implement application exception handling.

### Milestone 3 — PDF Processing
- [x] Implement PDF upload.
- [x] Validate uploaded files.
- [x] Extract text using PyMuPDF.
- [x] Preserve page metadata.
- [x] Handle invalid, encrypted, and empty PDFs.
- [x] Implement document metadata and page storage.

### Milestone 4 — Chunking and Embeddings
- [x] Implement text chunking.
- [x] Configure chunk size and overlap.
- [x] Integrate Sentence Transformers.
- [x] Generate embeddings locally.
- [x] Support GPU acceleration.
- [x] Validate embedding output.

### Milestone 5 — Vector Database
- [x] Integrate ChromaDB.
- [x] Configure persistent storage.
- [x] Store document chunks.
- [x] Store chunk metadata.
- [x] Implement similarity search.
- [x] Implement document-level filtering.
- [x] Implement document vector cleanup.

### Milestone 6 — RAG Pipeline
- [x] Implement retrieval service.
- [x] Integrate Gemini API.
- [x] Construct context-aware prompts.
- [x] Generate answers.
- [x] Implement source citations.
- [x] Handle insufficient evidence.
- [x] Validate generated citations.
- [x] Return retrieval and generation metadata.

### Milestone 7 — Frontend
- [x] Initialize Vue and Vite.
- [x] Configure TypeScript.
- [x] Configure Tailwind CSS.
- [x] Implement document upload UI.
- [x] Display uploaded documents.
- [x] Implement document deletion.
- [x] Implement chat interface.
- [x] Connect frontend to backend APIs.
- [x] Display source citations.
- [x] Display retrieved source and chunk information.
- [x] Display retrieval and generation metadata.
- [x] Add loading and error states.
- [x] Implement provider and model information/settings interface.

### Milestone 8 — Testing and Initial Release
- [x] Add backend unit tests.
- [x] Add API integration tests.
- [x] Test document retrieval.
- [x] Test answer grounding.
- [x] Mock external generation-provider calls in routine tests.
- [x] Verify the backend test suite.
- [x] Build the frontend.
- [x] Verify full-stack application functionality.
- [x] Configure and verify GitHub Actions CI.
- [x] Prepare project documentation.
- [x] Establish initial application release v0.1.0.

## 6. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/documents/upload` | Upload PDF |
| GET | `/api/v1/documents` | List documents |
| GET | `/api/v1/documents/{id}` | Document details |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| POST | `/api/v1/chat` | Ask questions |

## 7. Testing Strategy

- Valid PDF extraction.
- Invalid PDF handling.
- Empty and encrypted document handling.
- Chunking correctness.
- Embedding generation.
- Vector similarity search.
- Document-specific retrieval.
- Citation correctness.
- Unsupported question handling.
- API validation and error handling.
- Prompt construction and generation behavior.
- Frontend production build.
- Full-stack API integration.

## 8. Engineering Guidelines

- Keep backend services modular.
- Separate API routes, schemas, and business logic.
- Use environment variables for configuration.
- Never commit secrets, uploaded PDFs, or generated database/vector data.
- Write tests for important functionality.
- Use feature branches for development.
- Merge changes through pull requests.
- Keep the main branch stable.
- Automate quality checks using GitHub Actions.
- Mock external providers in routine automated tests.
- Keep production-readiness improvements separate from the initial MVP scope.

## 9. Scope and Limitations

### Initial Application
- PDF documents only.
- Text-based PDF extraction.
- Local embedding generation.
- Gemini API for answer generation.
- Single-user application.
- Local persistent document and vector storage.
- No production authentication or multi-user authorization.

### Future Enhancements
- OCR for scanned documents.
- Hybrid search.
- Retrieval reranking.
- Retrieval quality evaluation.
- Authentication and multi-user support.
- Background document processing.
- Advanced document management.
- Production deployment and monitoring.
- Improved security and reliability.