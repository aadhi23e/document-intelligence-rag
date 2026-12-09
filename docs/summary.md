
# Project Summary — Document Intelligence RAG

## Project Information

| Field | Value |
|---|---|
| Project | Document Intelligence RAG |
| Portfolio ID | AI-06 |
| Version | 0.1.0 |
| Difficulty | Medium |
| Status | Initial Setup |
| Backend | FastAPI |
| Frontend | Vue 3 + Vite |
| Language | Python 3.14 + TypeScript |

## Project Description

Document Intelligence RAG is a full-stack AI application for searching and asking questions about PDF documents.

It uses semantic retrieval to identify relevant document content and an LLM to generate answers with source citations.

## Current Architecture

### Backend
- FastAPI
- PyMuPDF
- Sentence Transformers
- ChromaDB
- Google Gemini API

### Frontend
- Vue 3
- Vite
- TypeScript
- Tailwind CSS

## Environment Decisions

- Development environment: WSL 2 Ubuntu.
- Host operating system: Windows 11.
- Python version: 3.14 (will remain unchanged).
- Embeddings: Local Sentence Transformers model.
- Initial embedding execution: CPU.
- LLM generation: Gemini API.
- Vector storage: ChromaDB with persistent storage.
- Version control: Git and GitHub.

## GitHub Workflow

For this medium-sized project:

- GitHub Issues for task tracking.
- Feature branches for development.
- Pull Requests for merging changes.
- GitHub Actions for automated testing.
- GitHub Releases for stable versions.

GitHub Projects are intentionally excluded from this project.

## Current Progress

### Completed
- [x] GitHub repository created.

### In Progress
- [ ] Local repository cloned and configured.
- [ ] Development environment verified.
- [ ] Project structure created.
- [ ] Documentation created.

### Pending
- [ ] Backend initialization.
- [ ] PDF extraction.
- [ ] Text chunking.
- [ ] Embedding generation.
- [ ] ChromaDB integration.
- [ ] RAG implementation.
- [ ] Frontend implementation.
- [ ] Automated testing.
- [ ] Version 1.0.0 release.

## Important Decisions

1. Python 3.14 will not be downgraded.
2. All development will happen inside WSL.
3. Backend and frontend will remain separate.
4. Embeddings will initially run locally.
5. Gemini will handle answer generation.
6. Document citations must include page references.
7. The application must avoid generating unsupported answers.

## Next Step

Complete the initial project setup and verify Node.js, npm, Python, and Git.

Then initialize the FastAPI backend.
