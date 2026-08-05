"""
Standalone embedding API for bge-small, sized to fit Render's free web
service (512MB RAM, 0.1 CPU). Uses `fastembed` (ONNX Runtime under the
hood) instead of sentence-transformers/torch — torch alone is close to
the whole free-tier RAM budget, ONNX Runtime is not.
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
API_KEY = os.getenv("EMBEDDING_API_KEY", "")

model_holder: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Loaded once per container start. On Render's free tier the
    # container spins down after ~15 min idle, so the first request
    # after a nap pays this cost again (a few seconds).
    model_holder["model"] = TextEmbedding(model_name=MODEL_NAME)
    yield
    model_holder.clear()


app = FastAPI(title="bge-small Embedding Service", lifespan=lifespan)


class EmbedRequest(BaseModel):
    texts: list[str]
    model: str | None = None


class EmbedResponse(BaseModel):
    embeddings: list[list[float]]
    model: str


def check_api_key(x_api_key: str | None):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(401, "Invalid or missing X-API-Key")


@app.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/embed", response_model=EmbedResponse)
async def embed(req: EmbedRequest, x_api_key: str | None = Header(default=None)):
    check_api_key(x_api_key)
    if not req.texts:
        raise HTTPException(400, "texts must be a non-empty list")
    if len(req.texts) > 256:
        raise HTTPException(400, "Max 256 texts per request on this free instance")

    model = model_holder["model"]
    vectors = list(model.embed(req.texts))
    return EmbedResponse(embeddings=[v.tolist() for v in vectors], model=MODEL_NAME)
