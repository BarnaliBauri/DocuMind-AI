# DocuMind AI

**Intelligent Document Analysis and Research Assistant**

DocuMind AI is a full-stack application for uploading, understanding, searching, and analyzing documents with locally hosted AI models.

## Features

- User authentication and document management
- PDF, DOCX, and TXT document processing
- Document collections
- AI-powered chat with document context
- Semantic search and source references
- Document summarization
- Document comparison
- Structured information extraction
- MCQ generation and flashcards
- Source Explorer and export functionality

## Technology Stack

**Backend**
- Python
- FastAPI
- SQLite
- FastEmbed
- Ollama

**Frontend**
- React
- TypeScript
- Vite

**Local AI**
- Ollama
- Qwen 2.5 (1.5B)
- BAAI/bge-small-en-v1.5 embeddings

## Local Development

### Prerequisites

- Python
- Node.js and npm
- Ollama

### Backend

Create and activate your Python virtual environment, install the project dependencies, and configure the backend environment using `backend/.env.example`.

Run the backend from the backend directory:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

API documentation: http://127.0.0.1:8000/docs

### Frontend

Configure the frontend environment using `frontend/.env.example`.

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite.

### Local AI service

Install and start Ollama, then pull the configured model:

```powershell
ollama pull qwen2.5:1.5b
```

Ensure the backend environment points to the running Ollama service.

## Configuration and Data

- Never commit real `.env` files or credentials.
- Local databases and uploaded documents are excluded from this repository.
- Use the provided `.env.example` files as configuration templates.
- AI inference is designed to use a locally running Ollama service.

## Project Status

This project has been tested locally. Cloud deployment requires additional configuration for the backend, persistent storage, and AI inference service.

## License

No license has been assigned yet. All rights reserved unless a license is added by the project owner.
