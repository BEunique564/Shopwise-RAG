-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Product catalog (embeddings table is created by LangChain on first ingest)
CREATE TABLE IF NOT EXISTS products (
    id VARCHAR PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    price NUMERIC,
    category TEXT,
    image_url TEXT
);
