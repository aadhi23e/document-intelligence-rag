
# Document Intelligence RAG

An AI-powered document assistant that allows users to upload PDF documents, search their contents using semantic search, and ask questions with answers supported by source citations.

## Overview

Searching through large collections of documents manually can be time-consuming.

Document Intelligence RAG solves this problem using Retrieval-Augmented Generation (RAG).

Users can upload PDF documents and ask questions about their contents. The application retrieves relevant information from the uploaded documents and uses a Large Language Model (LLM) to generate evidence-based answers with source references.

## Features

### Planned Features

- PDF document upload and validation
- PDF text extraction
- Text chunking with configurable overlap
- Local text embeddings
- Persistent vector storage
- Semantic similarity search
- LLM-powered question answering
- Source citations with document names and page numbers
- Multiple document support
- Document management
- REST API
- Web-based chat interface

## Technology Stack

| Component | Technology |
|---|---|
| Backend | FastAPI |
| Programming Language | Python 3.14 |
| PDF Extraction | PyMuPDF |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| LLM Provider | Google Gemini API |
| Frontend | Vue 3 |
| Build Tool | Vite |
| Language | TypeScript |
| Styling | Tailwind CSS |
| Testing | Pytest |
| Version Control | Git |
| CI/CD | GitHub Actions |

## Architecture

The application consists of two major workflows.

### Document Ingestion

1. Upload a PDF document.
2. Extract text and page numbers.
3. Split extracted text into chunks.
4. Generate vector embeddings.
5. Store embeddings and metadata in ChromaDB.

### Question Answering

1. Receive a user question.
2. Generate an embedding for the question.
3. Retrieve relevant document chunks.
4. Pass the retrieved context to the LLM.
5. Generate an evidence-based answer.
6. Return the answer with source citations.

## Project Structure

```text
document-intelligence-rag/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── services/
│   │   ├── schemas/
│   │   └── main.py
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/
│       ├── views/
│       ├── services/
│       └── types/
├── docs/
│   ├── plan.md
│   └── summary.md
└── .github/
    └── workflows/
```

## Development Environment

The project is developed using:

- Windows 11
- WSL 2 with Ubuntu
- Python 3.14
- Node.js and npm
- Visual Studio Code

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/document-intelligence-rag.git
cd document-intelligence-rag
```

### 2. Backend setup

```bash
cd backend

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt
```

### 3. Frontend setup

```bash
cd frontend
npm install
```

### 4. Environment configuration

Create a `.env` file in the backend directory.

Configure the required environment variables using [backend/.env.example](backend/.env.example) as a reference.

Never commit API keys or other secrets.

## Documentation

- [Project Plan](docs/plan.md)
- [Project Summary](docs/summary.md)

## Development Status

**Current Status:** Initial project setup

This project is under active development.

## Future Improvements

- OCR support for scanned PDFs
- Document collection management
- Advanced retrieval strategies
- Hybrid search
- Reranking
- Streaming responses
- User authentication
- Document-level access control

## License

To be determined.
