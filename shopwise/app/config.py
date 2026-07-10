import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing required env: {name}")
    return value


DATABASE_URL: str = _require("DATABASE_URL")
OPENAI_API_KEY: str = _require("OPENAI_API_KEY")

COHERE_API_KEY: str | None = os.getenv("COHERE_API_KEY")
REDIS_URL: str | None = os.getenv("REDIS_URL")

UPLOAD_FOLDER: str = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
VECTOR_TABLE: str = os.getenv("VECTOR_TABLE", "langchain_pg_embedding")
RETRIEVAL_K: int = int(os.getenv("RETRIEVAL_K", "5"))
RERANK_TOP_N: int = int(os.getenv("RERANK_TOP_N", "3"))
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "100"))
