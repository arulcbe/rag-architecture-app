Here is a complete, copy-paste-ready `README.md` for your `rag-architecture-app` repository:

```markdown
# Spotify Architecture RAG Q&A App

A containerized Retrieval-Augmented Generation (RAG) application that lets you ask questions grounded in the `spotify_web_app_architecture.pdf` document.

## Architecture

This project runs two services orchestrated with Docker Compose:

* **Backend (`FastAPI`):** Handles PDF loading (`PyPDFLoader`), text chunking (`RecursiveCharacterTextSplitter`), OpenAI embeddings (`text-embedding-3-small`), persistent vector storage (`ChromaDB`), and RAG-based Q&A using `gpt-4o-mini`.
* **Frontend (`Streamlit`):** Interactive chat interface for indexing the PDF, adjusting the number of retrieved chunks (`top_k`), asking questions, and inspecting the exact source chunks and page numbers.

## Folder Structure

```text
rag-architecture-app/
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── data/
│   └── spotify_web_app_architecture.pdf
├── vector_db/              # Created automatically (persists ChromaDB index)
├── docker-compose.yml
├── .env                    # Local secrets (gitignored — do not commit)
├── .gitignore
└── README.md
```

## Prerequisites

* [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
* An [OpenAI API key](https://platform.openai.com/api-keys)

## Setup

1. **Clone the repository**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/rag-architecture-app.git
   cd rag-architecture-app
   ```

2. **Create a `.env` file** in the root folder (`rag-architecture-app/.env`) with the following values:
   ```env
   OPENAI_API_KEY=sk-your-actual-key-here
   OPENAI_MODEL=gpt-4o-mini
   OPENAI_EMBEDDING_MODEL=text-embedding-3-small
   PDF_PATH=/app/data/spotify_web_app_architecture.pdf
   VECTOR_DB_DIR=/app/vector_db
   ```
   *(Replace `sk-your-actual-key-here` with your real OpenAI API key. `.env` is already excluded by `.gitignore`.)*

3. **Verify your PDF is in place**
   ```text
   data/spotify_web_app_architecture.pdf
   ```

## How to Run

Build and start both containers with Docker Compose:

```bash
docker compose up --build
```

*(To run in the background, add `-d`: `docker compose up --build -d`.)*

To stop the app:
```bash
docker compose down
```

## Using the App

1. Open the **Streamlit UI** at [http://localhost:8501](http://localhost:8501).
2. In the left sidebar, confirm it shows **Backend: Connected**.
3. Click **Index / Re-index PDF** to load, chunk, embed, and store the PDF in ChromaDB (the sidebar will update to **Vector Index: Ready**).
4. Ask questions in the chat box and expand **View Source Context** under any answer to inspect the retrieved chunks and page numbers.

*(You can also view the FastAPI Swagger docs at [http://localhost:8000/docs](http://localhost:8000/docs) or trigger indexing via `curl -X POST http://localhost:8000/ingest`.)*

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Checks backend status, PDF existence, and whether the vector index is ready |
| `POST` | `/ingest` | Loads, chunks, embeds, and saves the PDF into ChromaDB |
| `POST` | `/query` | Retrieves `top_k` relevant chunks and returns a grounded answer with sources |

## Sample Questions

* *"What databases and storage systems are used in this architecture, and what is each one used for?"*
* *"Which microservices handle media uploads, transcoding, and streaming?"*
* *"What are the Next.js routes for the Creator portal and the Admin panel?"*
* *"What is the estimated monthly AWS bill for serving 100,000 daily users?"* *(Hallucination test — should say it was not found in the document.)*
```
