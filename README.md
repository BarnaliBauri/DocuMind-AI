# DocuMind AI

### Intelligent Document Analysis and Research Assistant

DocuMind AI is an AI-powered document intelligence platform that helps users upload, understand, search, compare, and extract meaningful information from their documents.

It combines **Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), semantic search, and AI-powered document processing** to transform static documents into an interactive knowledge base.

Users can interact with their documents, generate summaries, create quizzes and flashcards, compare multiple documents, and extract structured information through an intuitive web interface.

---

## Live Demo

- **Frontend:** https://documind-ai-alpha-lake.vercel.app/
- **Backend API:** https://documind-ai-api-2duq.onrender.com
- **GitHub Repository:** https://github.com/BarnaliBauri/DocuMind-AI

---

## Screenshots

### Landing Page
![Landing Page](Screenshots/Index.png)

### Dashboard
![Dashboard](Screenshots/Dashboard.png)

### User Authentication

| Login | Signup |
|---|---|
| ![Login](Screenshots/Login.png) | ![Signup](Screenshots/Signup.png) |

### Document Management
![Documents](Screenshots/Documents.png)

### AI Chat
![AI Chat](Screenshots/AIChat.png)

### Semantic Search
![Semantic Search](Screenshots/SemanticSearch.png)

### AI Summarization
![Summarization](Screenshots/Summarization.png)

### Document Comparison
![Comparison](Screenshots/Comparison.png)

### MCQ Generation
![MCQ](Screenshots/MCQ.png)

### Flashcards
![Flashcards](Screenshots/Flashcard.png)

### Information Extraction
![Information Extraction](Screenshots/ImageExtraction.png)

### Collections
![Collections](Screenshots/Collections.png)

### Source Explorer
![Source Explorer](Screenshots/SourceExplorer.png)

### Export Center
![Export Center](Screenshots/ExportCenter.png)

### Settings
![Settings](Screenshots/Settings.png)

---

## Key Features

### 1. Document Management
- Upload PDF, DOCX, and TXT documents.
- Extract and process document content.
- Split documents into manageable text chunks.
- Generate vector embeddings for semantic retrieval.
- View, search, and manage uploaded documents.
- Reprocess documents when needed.

### 2. AI-Powered Chat
- Ask natural-language questions about uploaded documents.
- Generate context-aware answers using RAG.
- Retrieve relevant document chunks.
- Display source references to support generated answers.
- Maintain conversation history.

### 3. Semantic Search
- Search documents based on meaning rather than exact keywords.
- Retrieve relevant document passages using vector similarity.
- Explore relevant information across uploaded documents.

### 4. AI Summarization
- Generate AI-powered document summaries.
- Generate instant extractive summaries.
- Identify important topics and key information.
- Reduce the time required to understand lengthy documents.

### 5. Document Comparison
- Compare multiple documents.
- Identify similarities and differences.
- Generate AI-assisted comparison insights.

### 6. MCQ Generation
- Automatically generate multiple-choice questions from document content.
- Create interactive quiz sessions.
- Submit answers and review results.

### 7. AI Flashcards
- Generate study flashcards from uploaded documents.
- Review important concepts and information.
- Support document-based learning.

### 8. Information Extraction
- Extract structured information from documents.
- Organize important information into categories.
- Convert unstructured document content into useful outputs.

### 9. Research Reports
- Generate structured reports using document information.
- Organize extracted knowledge into readable sections.

### 10. Collections and Source Explorer
- Organize documents into collections.
- Explore relevant sources and retrieved document content.

### 11. Export Center
- Export supported AI-generated outputs.
- Organize generated information for further use.

### 12. Authentication and Security
- User registration and login.
- JWT-based authentication.
- Password hashing.
- User-specific document and conversation access.
- Protected application routes.

---

## Technology Stack

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS
- React Router
- Axios
- TanStack React Query
- Lucide React

### Backend
- Python
- FastAPI
- Pydantic
- SQLite
- JWT Authentication
- Argon2 Password Hashing

### AI and Machine Learning
- Large Language Models (LLMs)
- Retrieval-Augmented Generation (RAG)
- Ollama
- Groq API
- Qwen 2.5
- FastEmbed
- BAAI/bge-small-en-v1.5
- Vector Embeddings
- Semantic Similarity Search

### Document Processing
- PDF Processing
- DOCX Processing
- Text Extraction
- Document Chunking
- Page-aware Processing

### Deployment
- Frontend: Vercel
- Backend: Render
- Document Storage: Supabase Storage

---

## System Architecture

```text
                 USER
                   |
                   v
          React + TypeScript
              Frontend
                   |
                   v
             FastAPI Backend
                   |
          +--------+--------+
          |        |        |
          v        v        v
       Auth    Documents   AI APIs
          |        |        |
          |        v        |
          |   Text Extraction
          |        |
          |        v
          |   Text Chunking
          |        |
          |        v
          |   FastEmbed
          |        |
          |        v
          |   Vector Embeddings
          |        |
          |        v
          |   Semantic Retrieval
          |        |
          +--------+
                   |
                   v
             RAG Pipeline
                   |
                   v
               LLM Model
                   |
                   v
           Contextual AI Response
                   |
                   v
                Frontend
```

---

## Project Structure

```text
DocuMind-AI/
|
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |-- core/
|   |   |-- db/
|   |   |-- models/
|   |   |-- repositories/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- main.py
|   |
|   |-- storage/
|   |-- tests/
|   |-- requirements.txt
|   |-- .env.example
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- components/
|   |   |-- pages/
|   |   |-- services/
|   |   |-- hooks/
|   |   |-- types/
|   |   |-- App.tsx
|   |   |-- main.tsx
|   |
|   |-- package.json
|   |-- vite.config.ts
|
|-- Screenshots/
|
|-- .gitignore
|-- README.md
```

---

## Installation and Setup

### Prerequisites

Install the following:

- Python 3.11 or compatible version supported by the project dependencies.
- Node.js and npm.
- Git.
- Ollama for local LLM inference, if using the local provider.

### 1. Clone the Repository

```bash
git clone https://github.com/BarnaliBauri/DocuMind-AI.git

cd DocuMind-AI
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your environment file from the example:

```powershell
Copy-Item .env.example .env
```

Configure the required environment variables in `.env`. Use your own credentials and never commit secret keys.

Start the backend:

```bash
uvicorn app.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Local LLM Setup

To use Ollama locally, install Ollama and pull the model:

```bash
ollama pull qwen2.5:1.5b
```

Start Ollama:

```bash
ollama serve
```

Configure the backend to use the Ollama provider in your environment settings.

Alternatively, configure the Groq provider with your own API key.

### 4. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create a `.env` file and configure the backend URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the development server:

```bash
npm run dev
```

Open the application:

```text
http://localhost:5173
```

---

## Running Tests

From the backend directory, run:

```bash
pytest
```

---

## Environment Variables

Configure the variables required by your deployment in `backend/.env`.

Do not publish API keys, database credentials, JWT secrets, or other sensitive configuration values.

Refer to `.env.example` for the project's environment variable template.

---

## API Documentation

DocuMind AI provides REST API endpoints through FastAPI.

The API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

The deployed API is available at:

https://documind-ai-api-2duq.onrender.com

---

## Future Enhancements

- Advanced AI agent workflows.
- Improved multi-document reasoning.
- More efficient embedding and retrieval pipelines.
- Enhanced document visualization.
- More export formats.
- Improved LLM response optimization.
- Advanced evaluation and monitoring.
- Additional document intelligence capabilities.

---

## Learning Outcomes

This project demonstrates practical implementation of:

- Full-stack application development.
- REST API development using FastAPI.
- Authentication and authorization.
- LLM integration.
- Retrieval-Augmented Generation.
- Embedding generation and semantic search.
- Document ingestion and processing pipelines.
- Vector-based information retrieval.
- AI-powered content generation.
- Deployment of full-stack AI applications.

---

## Author

**Barnali Bauri**

GitHub: https://github.com/BarnaliBauri

---

## License

This project is available for educational and portfolio purposes. Add a formal license file if you intend to grant specific reuse and distribution permissions.

---

**DocuMind AI — Transforming Documents into Intelligent Knowledge.**
