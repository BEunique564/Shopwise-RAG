# 🛍️ Shopwise-RAG — Production-Grade Hybrid RAG for E-Commerce

> **Hinglish Shopping Assistant** — Smart product search jo Hindi-English mix mein baat kare aur sahi product recommend kare!

---

## 📸 Yeh kya hai?

**Shopwise-RAG** ek production-ready, scalable RAG (Retrieval-Augmented Generation) system hai jo **e-commerce product search** ke liye bana hai. Ismein **hybrid search** ka use kiya gaya hai — combining **keyword search (BM25)** + **vector search (pgvector)** for maximum accuracy.

### Architecture Overview

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  User Query │────▶│  Hybrid Retriever │────▶│  Cross-Encoder   │
│  (Hinglish) │     │  (BM25 + Vector)  │     │  Reranker        │
└─────────────┘     └────────┬─────────┘     └────────┬────────┘
                             │                        │
                             ▼                        ▼
                      ┌──────────────┐       ┌──────────────────┐
                      │  pgvector DB │       │  LLM (GPT-4o)    │
                      │  (PostgreSQL)│       │  Hinglish Answer │
                      └──────────────┘       └──────────────────┘
```

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🔤 **Hybrid Search** | BM25 keyword search + pgvector dense search = best results |
| 🧠 **Hinglish LLM** | GPT-4o / Azure OpenAI se Hinglish (Hindi+English) mein jawab |
| ⚡ **Redis Cache** | Semantic caching for fast repeated queries |
| 🔄 **Cross-Encoder Reranker** | Cohere / BGE reranker se results ko re-score |
| 📊 **Prometheus Metrics** | Production monitoring ready (`/metrics`) |
| 🛡️ **Rate Limiting** | Slowapi se request throttling |
| 🐳 **Docker Compose** | Ek command mein sab kuch up |
| 🔄 **CI/CD** | GitHub Actions pipeline included |
| 📁 **CSV/JSON Ingest** | File upload se products daalo |
| 📈 **RAGAS Evaluation** | Built-in evaluation toolkit |

---

## 🏗️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **API Framework** | FastAPI + Uvicorn |
| **Vector Database** | PostgreSQL + pgvector |
| **Embeddings** | OpenAI `text-embedding-3-small` |
| **LLM** | OpenAI GPT-4o mini |
| **Reranker** | Cohere `rerank-multilingual-v3.0` / BGE |
| **Cache** | Redis (semantic cache) |
| **Keyword Search** | BM25 (`rank_bm25`) |
| **Monitoring** | Prometheus |
| **Container** | Docker + Docker Compose |
| **CI/CD** | GitHub Actions |

---

## 🚀 Quick Start (2 minute setup)

### Prerequisites
- Docker & Docker Compose installed
- OpenAI API key

### 1. Clone karo

```bash
git clone https://github.com/BEunique564/Shopwise-RAG.git
cd Shopwise-RAG/shopwise
```

### 2. API key daalo

```bash
cp .env.example .env
# .env file mein apna OPENAI_API_KEY daalo
```

### 3. Docker se chalao

```bash
docker compose up --build -d
```

Yeh teen services start karega:

| Service | Port | Description |
|---------|------|-------------|
| **shopwise** | `8000` | FastAPI app |
| **postgres** | `5432` | PostgreSQL + pgvector |
| **redis** | `6379` | Redis cache + RedisInsight (`8001`) |

### ⚡ Railway pe Deploy (ek-click)

Railway pe deploy karna aur bhi aasan hai:

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?template=https://github.com/BEunique564/Shopwise-RAG/tree/main/shopwise)

**Ya manually:**

```bash
# Railway CLI install karo
npm i -g @railway/cli

# Railway login
railway login

# Project init
railway init

# Env vars daalo (Railway dashboard ya CLI se)
railway variables --set OPENAI_API_KEY=sk-xxxxx
railway variables --set DATABASE_URL=postgresql+psycopg://...
railway variables --set REDIS_URL=redis://...

# Database add karo (Railway PostgreSQL with pgvector)
railway add postgres

# Deploy karo
railway up
```

Railway automatically detects `railway.json` aur `Dockerfile`. PORT variable Railway khud set karta hai.

### 4. Data upload karo

```bash
# CSV file upload
curl -X POST http://localhost:8000/vectorize \
  -F "file=@uploads/product_real_data.csv"

# Ya phir API se check karo
curl http://localhost:8000/health
```

### 5. Search karo (Hinglish mein)

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "mujhe ek achha smartphone chahiye 50k ke under"}'
```

**Response aayega kuch aisa:**
```json
{
  "answer": "Bhai, 50k ke budget mein yeh options hai:\n\n1. **OnePlus 11R** — ₹45,999, badhiya camera aur fast charging\n2. **iPhone 15** — ₹49,900, ...",
  "products": [...],
  "latency_ms": 850.42
}
```

---

## 📁 Project Structure

```
Shopwise-RAG/
├── shopwise/                   # Main app directory
│   ├── app/
│   │   ├── api.py             # FastAPI routes (search, vectorize, health)
│   │   ├── search.py          # 🔍 Hybrid search logic (BM25 + Vector + Rerank)
│   │   ├── vectorization.py   # 📦 CSV → embeddings pipeline
│   │   ├── database.py        # 🗄️ PostgreSQL + pgvector connection
│   │   ├── models.py          # 📋 SQLAlchemy ORM models
│   │   ├── config.py          # ⚙️ Environment config
│   │   └── eval_rags.py       # 📊 RAGAS evaluation
│   ├── templates/             # HTML templates (index, search)
│   ├── uploads/               # CSV product data
│   ├── seed/                  # Test data for evaluation
│   ├── init-db/               # SQL init scripts
│   ├── Dockerfile             # 🐳 Multi-stage build
│   ├── docker-compose.yml     # 🐳 All services
│   ├── railway.json           # 🚂 Railway config
│   ├── .railwayignore         # 🚂 Railway ignore
│   └── requirements.txt       # 📦 Python dependencies
├── .github/workflows/         # 🔄 CI/CD pipeline
└── README.md                  # 📖 Yeh file
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Home page |
| `GET` | `/search` | Search page |
| `GET` | `/health` | Health check + uptime |
| `POST` | `/search` | `{ query, category? }` → AI answer |
| `POST` | `/vectorize` | Upload CSV → embedd → index |
| `GET` | `/metrics` | Prometheus metrics |

---

## ⚙️ Environment Variables

| Variable | Default | Required | Description |
|----------|---------|----------|-------------|
| `DATABASE_URL` | — | ✅ | PostgreSQL connection string |
| `OPENAI_API_KEY` | — | ✅ | OpenAI API key |
| `REDIS_URL` | — | ❌ | Redis URL for caching |
| `COHERE_API_KEY` | — | ❌ | Cohere API key for reranking |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | ❌ | OpenAI embedding model |
| `LLM_MODEL` | `gpt-4o-mini` | ❌ | OpenAI chat model |
| `RETRIEVAL_K` | `5` | ❌ | Number of docs to retrieve |
| `RERANK_TOP_N` | `3` | ❌ | Top-N after reranking |
| `CHUNK_SIZE` | `500` | ❌ | Text chunk size |

---

## 📈 Production Scale Ready

### Scaling Strategy

```
                         ┌──────────┐
                         │  Nginx   │
                         │ (Reverse │
                         │  Proxy)  │
                         └────┬─────┘
                    ┌─────────┼─────────┐
                    ▼         ▼         ▼
              ┌────────┐ ┌────────┐ ┌────────┐
              │ API    │ │ API    │ │ API    │
              │ Inst.1 │ │ Inst.2 │ │ Inst.3 │
              └───┬────┘ └───┬────┘ └───┬────┘
                  └────┬─────┴─────┬────┘
                       ▼           ▼
                 ┌──────────┐ ┌──────────┐
                 │PostgreSQL│ │  Redis   │
                 │(primary) │ │(cluster) │
                 │ + replica│ │          │
                 └──────────┘ └──────────┘
```

### Production Checklist

- [x] Multi-stage Docker build (slim image)
- [x] Health checks on all containers
- [x] CORS middleware configured
- [x] Rate limiting (slowapi, 60 req/min)
- [x] Prometheus metrics (`/metrics`)
- [x] Redis semantic caching (distance threshold 0.95)
- [x] Graceful error handling with try/except
- [x] Input validation (Pydantic models)
- [x] BM25 + Vector hybrid search for better recall
- [x] Cross-encoder reranking for precision
- [x] CI/CD pipeline with lint + test + docker
- [x] Resource limits in Docker Compose

### For Full Production Deploy

```bash
# 1. PostgreSQL primary + replica setup
# 2. Redis Cluster for HA caching
# 3. Nginx reverse proxy with SSL (Let's Encrypt)
# 4. Multiple API replicas behind load balancer
# 5. Systemd service / Kubernetes deployment
# 6. Centralized logging (ELK/Grafana Loki)
# 7. Database backups (pg_dump/pgBackRest)
```

---

## 🧪 Evaluation

```bash
# RAGAS evaluation chalao
cd shopwise
python -m app.eval_rags
```

Yeh metrics measure karta hai:
- **Faithfulness** — Answer kitna factual hai
- **Answer Relevancy** — Answer relevant hai ya nahi
- **Context Precision** — Retrieved docs mein se kitne relevant the
- **Context Recall** — Kitne relevant docs retrieve hue

---

## 🛠️ Development

```bash
cd shopwise
pip install -r requirements.txt
uvicorn app.api:app --reload
```

---

## 🧹 Clean Build

```bash
docker compose down -v  # Sab kuch delete (data bhi)
docker compose up --build -d  # Fresh start
```

---

## 🤝 Contribute

Issues kholo, PR bhejo, ya features suggest karo!

1. Fork karo
2. Branch banao (`git checkout -b feature/kuch-kamaal`)
3. Changes commit karo
4. Push karo
5. PR kholo

---

## 📜 License

MIT — Feel free to use in your project.

---

> 💡 **Tip:** Production mein OpenAI API key ko environment variable ke through daalo, kabhi `.env` file mein hardcode mat karo!
>>>>>>> 499bcb4 (Production-ready Shopwise-RAG: hybrid search (BM25+Vector), Hinglish LLM, Prometheus metrics, rate limiting, Docker Compose, Railway deploy, CI/CD)
