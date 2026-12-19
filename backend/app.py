import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Configuration from environment variables
PDF_PATH = os.getenv("PDF_PATH", "/app/data/spotify_web_app_architecture.pdf")
VECTOR_DB_DIR = os.getenv("VECTOR_DB_DIR", "/app/vector_db")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
COLLECTION_NAME = "spotify_architecture"

app = FastAPI(title="RAG Architecture Q&A API")

# Allow Streamlit frontend to communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str
    top_k: int = 4


class SourceChunk(BaseModel):
    page: Optional[int] = None
    content: str


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]


def get_embeddings() -> OpenAIEmbeddings:
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="OPENAI_API_KEY is not set in the environment.",
        )
    return OpenAIEmbeddings(model=OPENAI_EMBEDDING_MODEL)


def get_vector_store() -> Chroma:
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=VECTOR_DB_DIR,
    )


@app.get("/health")
def health_check():
    index_ready = os.path.exists(os.path.join(VECTOR_DB_DIR, "chroma.sqlite3"))
    return {
        "status": "ok",
        "pdf_exists": os.path.exists(PDF_PATH),
        "index_ready": index_ready,
    }


@app.post("/ingest")
def ingest_document():
    if not os.path.exists(PDF_PATH):
        raise HTTPException(
            status_code=404,
            detail=f"PDF file not found at {PDF_PATH}",
        )

    os.makedirs(VECTOR_DB_DIR, exist_ok=True)

    # 1. Load PDF
    loader = PyPDFLoader(PDF_PATH)
    documents = loader.load()

    # Debug print for Loader
    print("--- SAMPLE DOCUMENT ---", flush=True)
    print(documents[0], flush=True)
    print("-----------------------", flush=True)

    # 2. Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150,
    )
    chunks = splitter.split_documents(documents)

    # Debug print for Splitter
    print(f"Total pages: {len(documents)} -> Total chunks: {len(chunks)}", flush=True)
    print("--- CHUNK 0 ---", flush=True)
    print(chunks[0], flush=True)
    print("--- CHUNK 1 ---", flush=True)
    print(chunks[1], flush=True)
    print("---------------", flush=True)

    # 3. Clear existing collection cleanly without deleting the open SQLite file
    vector_store = get_vector_store()
    existing_ids = vector_store.get()["ids"]
    if existing_ids:
        vector_store.delete(ids=existing_ids)

    # 4. Add the newly created chunks
    vector_store.add_documents(chunks)

    stored = vector_store.get(include=["embeddings", "metadatas"])
    print(f"Total vectors saved in ChromaDB: {len(stored['ids'])}", flush=True)
    print(f"Dimensions per vector: {len(stored['embeddings'][0])}", flush=True)
    print(f"First 5 numbers of Chunk 0 vector: {stored['embeddings'][0][:5]}", flush=True)

    return {
        "message": "Document indexed successfully.",
        "pages_loaded": len(documents),
        "chunks_created": len(chunks),
    }


@app.post("/query", response_model=QueryResponse)
def query_document(request: QueryRequest):
    if not os.path.exists(os.path.join(VECTOR_DB_DIR, "chroma.sqlite3")):
        raise HTTPException(
            status_code=400,
            detail="Vector index not found. Please run /ingest first.",
        )

    vector_store = get_vector_store()
    docs = vector_store.similarity_search(request.question, k=request.top_k)

    context_parts = []
    sources = []
    for doc in docs:
        page_num = doc.metadata.get("page")
        # PyPDFLoader uses 0-based page indexing
        display_page = page_num + 1 if isinstance(page_num, int) else None
        context_parts.append(f"[Page {display_page}]: {doc.page_content}")
        sources.append(SourceChunk(page=display_page, content=doc.page_content))

    context_text = "\n\n---\n\n".join(context_parts)

    prompt = f"""You are a helpful technical architecture assistant.
Answer the user's question strictly using the provided context from `spotify_web_app_architecture.pdf`.
If the answer is not in the context, say that you could not find that information in the document.
Keep your answer clear, concise, and well-structured.

Context:
{context_text}

Question: {request.question}
Answer:"""

    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0)
    response = llm.invoke(prompt)

    return QueryResponse(
        answer=response.content,
        sources=sources,
    )
