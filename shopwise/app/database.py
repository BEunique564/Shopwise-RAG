from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from langchain_openai import OpenAIEmbeddings
from langchain_postgres.v2.async_vectorstore import AsyncPGVectorStore
from langchain_postgres.v2.engine import PGEngine

from . import config

Base = declarative_base()

ASYNC_ENGINE: AsyncEngine = create_async_engine(
    config.DATABASE_URL,
    pool_pre_ping=True,
)

PG_ENGINE = PGEngine.from_engine(ASYNC_ENGINE)
AsyncSessionLocal = sessionmaker(ASYNC_ENGINE, class_=AsyncSession)

embeddings = OpenAIEmbeddings(
    model=config.EMBEDDING_MODEL,
    openai_api_key=config.OPENAI_API_KEY,
)

_vector_store: AsyncPGVectorStore | None = None


async def get_vector_store() -> AsyncPGVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = await AsyncPGVectorStore.create(
            engine=PG_ENGINE,
            embedding_service=embeddings,
            table_name=config.VECTOR_TABLE,
        )
    return _vector_store


async def init_db() -> None:
    """Create SQLAlchemy tables and ensure the vector store is ready."""
    async with ASYNC_ENGINE.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await get_vector_store()
