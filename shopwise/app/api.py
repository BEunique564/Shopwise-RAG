from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from prometheus_client import make_asgi_app, Counter, Histogram
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import asyncio
import time

from .search import search_products_async
from .vectorization import run_vectorize_async

app = FastAPI(title="Shopwise-RAG", version="1.0.0")
templates = Jinja2Templates(directory="shopwise/templates")

limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.mount("/metrics", make_asgi_app())

query_counter = Counter("shopwise_queries_total", "Total queries", ["status"])
query_latency = Histogram("shopwise_query_latency_seconds", "Query latency", buckets=[0.1, 0.5, 1, 2, 5, 10])

_vectorize_lock = asyncio.Lock()
_start_time = time.time()


class SearchQuery(BaseModel):
    query: str
    category: str = None


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/search")
def search_page(request: Request):
    return templates.TemplateResponse("search.html", {"request": request})


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": "1.0.0",
        "uptime_seconds": round(time.time() - _start_time, 2),
    }


@app.post("/vectorize")
async def vectorize():
    start = time.perf_counter()
    async with _vectorize_lock:
        try:
            stats = await run_vectorize_async()
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)
    elapsed = time.perf_counter() - start
    return {"message": "Products vectorized successfully!", "stats": stats, "latency_ms": round(elapsed * 1000, 2)}


@app.post("/search")
async def search(q: SearchQuery):
    start = time.perf_counter()
    try:
        answer, products, contexts = await search_products_async(q.query, category_filter=q.category)
    except Exception as e:
        query_counter.labels(status="error").inc()
        return JSONResponse({"error": str(e)}, status_code=500)

    elapsed = time.perf_counter() - start
    query_counter.labels(status="success").inc()
    query_latency.observe(elapsed)

    return {
        "answer": answer,
        "products": products,
        "contexts": contexts,
        "latency_ms": round(elapsed * 1000, 2),
    }
