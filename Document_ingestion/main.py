
from pydantic import BaseModel, Field
import requests

import shutil
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from qdrant_client.http.exceptions import ApiException

from extractors import SUPPORTED_TYPES
from ingest import DATA_FOLDER, ingest, ingest_file
from retrieval import retrieve
from rag import ask
app = FastAPI(title="Document Ingestion API")


class SearchRequest(BaseModel):
    question: str = Field(min_length=1)
    limit: int = Field(default=3, ge=1, le=10)


@app.exception_handler(requests.RequestException)
def ollama_unavailable(request, error):
    return JSONResponse(
        status_code=503,
        content={"detail": "Embedding service (Ollama) is unavailable. Is Ollama running?"},
    )


@app.exception_handler(ApiException)
def qdrant_unavailable(request, error):
    return JSONResponse(
        status_code=503,
        content={"detail": "Vector database (Qdrant) request failed. Is Qdrant running, and has /ingest been run?"},
    )
    
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
def ingest_documents():
    try:
        return ingest()
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/search")
def search_documents(request: SearchRequest):
    results = retrieve(request.question, request.limit)
    return {"question": request.question, "results": results}

@app.post("/upload")
def upload_document(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    if Path(filename).suffix.lower() not in SUPPORTED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {sorted(SUPPORTED_TYPES)}",
        )

    destination = Path(DATA_FOLDER) / filename
    with destination.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    try:
        return ingest_file(destination)
    except ValueError as error:
        destination.unlink()
        raise HTTPException(status_code=400, detail=str(error))

@app.post("/ask")
def ask_question(request: SearchRequest):
    return ask(request.question, request.limit)    
