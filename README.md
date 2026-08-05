# bge-small Embedding Service (Render, free tier)

A minimal FastAPI service that embeds text with `BAAI/bge-small-en-v1.5`
using [`fastembed`](https://github.com/qdrant/fastembed) (ONNX Runtime),
not `sentence-transformers`/`torch`. This matters on Render's free tier:
torch alone is close to the entire 512MB RAM budget; ONNX Runtime is not.

## Deploy

1. Push this folder to its own GitHub repo (or a subfolder Render can
   target with a custom root directory).
2. On [Render](https://render.com), **New → Blueprint**, point it at the
   repo — `render.yaml` here defines everything. Or **New → Web Service**
   manually with:
   - Runtime: Python 3
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - Plan: Free
3. Render auto-generates `EMBEDDING_API_KEY` (see `render.yaml`) — copy
   it from the service's Environment tab.
4. In your RAG backend, set:
   ```
   EMBEDDING_URL=https://your-service.onrender.com
   EMBEDDING_API_KEY=<the generated key>
   USE_LOCAL_FALLBACK=false
   ```

## Free-tier limits to plan around

- **512MB RAM / 0.1 CPU.** bge-small's ONNX weights are ~130MB, so this
  fits — but batch size matters. The `/embed` endpoint caps requests at
  256 texts; keep the RAG platform's chunk batches under that.
- **Spins down after 15 minutes idle**, ~30-60s cold start on the next
  request. The backend's `embed_texts()` call uses a 90s timeout to
  absorb this. If you're demoing live, hit `/health` once beforehand to
  warm it up.
- **No persistent disk** on the free plan — the ONNX model downloads
  fresh from the Hugging Face Hub on every cold start (a few seconds,
  cached in memory for the container's lifetime).
- Render's free Postgres/Redis add-ons aren't used here; this service is
  stateless.

## API

```
POST /embed
{ "texts": ["some text", "more text"] }
→ { "embeddings": [[...], [...]], "model": "bge-small-en-v1.5" }

GET /health
→ { "status": "ok", "model": "bge-small-en-v1.5" }
```

Auth: send `X-API-Key: <EMBEDDING_API_KEY>` on every request. If
`EMBEDDING_API_KEY` is unset, auth is skipped (fine for local dev, not
for a public Render URL).
