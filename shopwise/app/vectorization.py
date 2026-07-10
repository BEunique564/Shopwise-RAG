import pandas as pd
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from langchain_postgres import DistanceStrategy, HNSWIndex
from langchain_postgres.v2.async_vectorstore import AsyncPGVectorStore

from . import config
from .database import AsyncSessionLocal, ASYNC_ENGINE, get_vector_store
from .models import Product

UPLOAD_DIR = Path(config.UPLOAD_FOLDER)


def _load_csv(filepath: str) -> pd.DataFrame:
    df = pd.read_csv(filepath, dtype={"id": str})
    required = ["id", "name", "description", "price", "category", "image_url"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    return df


def _prepare_documents(df: pd.DataFrame) -> tuple[list[str], list[dict]]:
    texts, metadatas = [], []
    for _, row in df.iterrows():
        texts.append(f"{row['name']} {row['description']}")
        metadatas.append({"product_id": str(row["id"]), "category": str(row["category"])})
    return texts, metadatas


def _chunk_documents(texts: list[str], metadatas: list[dict]):
    splitter = RecursiveCharacterTextSplitter(chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP)
    return splitter.create_documents(texts, metadatas=metadatas)


async def _store_products(df: pd.DataFrame) -> None:
    async with AsyncSessionLocal() as db:
        for _, row in df.iterrows():
            stmt = insert(Product).values(
                id=row["id"], name=row["name"], description=row["description"],
                price=row["price"], category=row["category"], image_url=row["image_url"],
            ).on_conflict_do_update(
                index_elements=["id"],
                set_={"name": row["name"], "description": row["description"],
                      "price": row["price"], "category": row["category"], "image_url": row["image_url"]},
            )
            await db.execute(stmt)
        await db.commit()


async def _clear_embeddings() -> None:
    async with ASYNC_ENGINE.begin() as conn:
        await conn.execute(text(f"TRUNCATE TABLE {config.VECTOR_TABLE}"))


async def _create_index(store: AsyncPGVectorStore) -> None:
    index = HNSWIndex(
        name="hnsw_idx", distance_strategy=DistanceStrategy.COSINE_DISTANCE, m=16, ef_construction=64,
    )
    await store.aapply_vector_index(index, concurrently=False)


def _resolve_csv_path(csv_path: str | None = None) -> Path:
    if csv_path:
        p = Path(csv_path)
        if not p.exists():
            raise ValueError(f"CSV not found: {csv_path}")
        return p
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(UPLOAD_DIR.glob("*.csv"))
    if not files:
        raise ValueError(f"No CSV in {UPLOAD_DIR}. Upload one first.")
    return files[0]


async def run_vectorize_async(csv_path: str | None = None) -> dict:
    filepath = _resolve_csv_path(csv_path)
    df = _load_csv(str(filepath))
    await _store_products(df)
    texts, metadatas = _prepare_documents(df)
    documents = _chunk_documents(texts, metadatas)
    store = await get_vector_store()
    await _clear_embeddings()
    await store.aadd_documents(documents)
    await _create_index(store)
    return {"source": str(filepath), "products": len(df), "chunks": len(documents)}
