# KnowSphere — Intelligent Enterprise Knowledge Assistant

KnowSphere is a full-stack Retrieval-Augmented Generation (RAG) application that allows users to upload documents and ask questions using natural language.

## Features

- Document ingestion and indexing
- Semantic and hybrid search
- Query transformation and reranking
- Conversational memory
- Source-based answer generation
- Real-time streaming responses
- Document management
- Persistent conversation history
- JWT authentication
- Role-based access control
- Audit logging and analytics APIs

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | FastAPI, Python |
| RAG Framework | LangChain |
| LLM | Google Gemini |
| Embeddings | Hugging Face |
| Vector Database | Qdrant |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT, Argon2 |

## Architecture

```text
React Frontend
      |
FastAPI Backend
      |
RAG Pipeline
      |
Hybrid Retrieval and Reranking
      |
Qdrant Vector Database
      |
Gemini Answer Generation

PostgreSQL stores users, documents,
authentication sessions and chat history.
```

## Installation

Create and activate a Python virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a PostgreSQL database and configure the environment:

```bash
cp .env.example .env
```

Set your database connection, Gemini API key,
JWT secret and other required configuration values.

Apply database migrations:

```bash
alembic upgrade head
```

## Run Backend

```bash
uvicorn api.server:app --host 127.0.0.1 --port 8001
```

## Run Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

API documentation: http://127.0.0.1:8001/docs

## Usage

1. Register or log in.
2. Upload a supported document.
3. Wait for document indexing.
4. Ask a question.
5. Review the generated answer and sources.

## Project Status

Local-development RAG application.

Production deployment, security hardening and
large-scale performance optimization are future improvements.