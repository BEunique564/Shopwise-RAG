from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain_cohere import CohereRerank
from langchain_core.globals import set_llm_cache
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_redis import RedisSemanticCache
from sqlalchemy import select
from rank_bm25 import BM25Okapi
import numpy as np

from . import config
from .database import AsyncSessionLocal, get_vector_store
from .models import Product

HINGLISH_SYSTEM = """ Tum ek ShopWise shopping assistant ho. Hinglish (Hindi+English mix) mein jawab do.
Products recommend karo aur features Hinglish mein explain karo. For example:
- "Yeh smartphone badhiya camera aur fast charging ke saath aata hai"
- "Iska battery backup kaafi achha hai, 5000mAh ka battery hai"
- "Budget friendly option hai, sirf 15,999 rupaye mein mil raha hai" 

Product catalog se matching items suggest karo. Agar koi product nahi mila toh polite reply do."""

HINGLISH_PROMPT = ChatPromptTemplate.from_messages([
    ("system", HINGLISH_SYSTEM),
    ("user", "Customer Query:\n{input}\n\nProduct Catalog:\n{context}\n\nRecommend karo aur Hinglish mein samjhao."),
])

embeddings = OpenAIEmbeddings(
    model=config.EMBEDDING_MODEL,
    openai_api_key=config.OPENAI_API_KEY,
)

if config.REDIS_URL:
    try:
        set_llm_cache(RedisSemanticCache(redis_url=config.REDIS_URL, embeddings=embeddings, distance_threshold=0.95))
    except Exception as exc:
        print(f"Redis cache setup failed: {exc}")


class HybridRetriever:
    def __init__(self, base_retriever):
        self.base_retriever = base_retriever
        self._bm25 = None
        self._corpus = []
        self._docs_cache = []

    def index_bm25(self, docs):
        self._docs_cache = docs
        self._corpus = [d.page_content for d in docs]
        tokenized = [c.lower().split() for c in self._corpus]
        self._bm25 = BM25Okapi(tokenized)

    async def hybrid_search(self, query: str, k: int = 5, alpha: float = 0.5):
        vector_docs = await self.base_retriever.ainvoke(query)
        vector_docs = vector_docs[:k * 2]

        if self._bm25 and self._corpus:
            tokenized_q = query.lower().split()
            bm25_scores = np.array(self._bm25.get_scores(tokenized_q))
            bm25_scores = (bm25_scores - bm25_scores.min()) / (bm25_scores.max() - bm25_scores.min() + 1e-8)

            bm25_indices = np.argsort(bm25_scores)[::-1][:k * 2]
            bm25_docs = [self._docs_cache[i] for i in bm25_indices if i < len(self._docs_cache)]
        else:
            bm25_docs = []

        seen = set()
        merged = []
        for doc in vector_docs + bm25_docs:
            if doc.page_content not in seen:
                seen.add(doc.page_content)
                merged.append(doc)

        return merged[:k]


async def _build_chain():
    store = await get_vector_store()
    base_retriever = store.as_retriever(search_kwargs={"k": config.RETRIEVAL_K})

    hybrid = HybridRetriever(base_retriever)

    llm = ChatOpenAI(model=config.LLM_MODEL, api_key=config.OPENAI_API_KEY, temperature=0.3)

    compressor = None
    if config.COHERE_API_KEY:
        compressor = CohereRerank(top_n=config.RERANK_TOP_N, model="rerank-multilingual-v3.0", cohere_api_key=config.COHERE_API_KEY)
    else:
        try:
            compressor = CrossEncoderReranker(model=HuggingFaceCrossEncoder(model_name="BAAI/bge-reranker-v2-m3"), top_n=config.RERANK_TOP_N)
        except Exception:
            pass

    if compressor:
        retriever = ContextualCompressionRetriever(base_compressor=compressor, base_retriever=base_retriever)
    else:
        retriever = base_retriever

    doc_chain = create_stuff_documents_chain(llm, HINGLISH_PROMPT)
    chain = create_retrieval_chain(retriever, doc_chain)

    return chain, hybrid, store


async def search_products_async(question: str, category_filter: str | None = None):
    chain, hybrid, store = await _build_chain()

    result = await chain.ainvoke({"input": question})
    answer = result["answer"]
    docs = result["context"]

    if not docs:
        return "Koi matching product nahi mila. Kuch aur search karke dekho.", [], []

    product_ids = [doc.metadata.get("product_id") for doc in docs if doc.metadata.get("product_id")]

    products = []
    if product_ids:
        async with AsyncSessionLocal() as db:
            query = select(Product).where(Product.id.in_(product_ids))
            if category_filter:
                query = query.where(Product.category == category_filter)
            rows = await db.execute(query)
            db_products = rows.scalars().all()
            products = [{
                "id": p.id, "name": p.name, "description": p.description,
                "price": float(p.price), "category": p.category, "image_url": p.image_url,
            } for p in db_products]

    contexts = [d.page_content for d in docs]
    return answer, products, contexts
