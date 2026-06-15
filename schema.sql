-- ============================================================
-- F1 VISA ASSISTANT — DATABASE SCHEMA
-- ============================================================
-- Run this in Supabase: Dashboard → SQL Editor → New Query → Paste → Run
--
-- WHAT THIS SETS UP:
-- 1. The pgvector extension (enables vector similarity search)
-- 2. documents table (your RAG corpus — chunked immigration docs with embeddings)
-- 3. users table (student profiles from onboarding)
-- 4. conversations table (chat history for memory)
-- 5. Search functions (vector search + keyword search)
-- ============================================================


-- Step 1: Enable the vector extension
-- This adds the "vector" data type to PostgreSQL so you can store embeddings
-- and do similarity search. Supabase has this built in, you just need to enable it.
CREATE EXTENSION IF NOT EXISTS vector;


-- Step 2: Documents table (your RAG corpus)
-- Each row is one chunk of one document, with its embedding vector.
CREATE TABLE IF NOT EXISTS documents (
    id BIGSERIAL PRIMARY KEY,
    
    -- What source this chunk came from
    source_name TEXT NOT NULL,        -- e.g., "USCIS Policy Manual Vol 2 Ch 3"
    source_url TEXT,                  -- e.g., "https://www.uscis.gov/policy-manual/..."
    page_number INTEGER,              -- which page in the PDF
    
    -- The actual text content of this chunk
    chunk_text TEXT NOT NULL,
    
    -- Metadata for filtering and debugging
    chunk_index INTEGER,              -- position of this chunk within the document
    document_type TEXT,               -- "policy_manual", "cfr", "sevp_guidance", "fact_sheet"
    
    -- The embedding vector — 1536 dimensions for OpenAI text-embedding-3-small
    embedding VECTOR(1536),
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


-- Step 3: Users table (student profiles)
-- Stores everything collected during onboarding.
-- This gets injected into every prompt so Claude can give personalized answers.
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    
    -- Academic info
    university TEXT NOT NULL,
    degree_level TEXT NOT NULL,         -- "bachelors", "masters", "phd"
    program TEXT NOT NULL,              -- e.g., "Computer Science"
    
    -- Immigration status details
    f1_start_date DATE,                -- when their F-1 status began
    i20_end_date DATE,                 -- when their I-20 expires
    opt_used BOOLEAN DEFAULT FALSE,    -- have they used OPT before?
    cpt_months_used INTEGER DEFAULT 0, -- how many months of CPT they've used
    stem_eligible BOOLEAN,             -- is their program STEM-designated?
    
    -- Current situation
    currently_employed BOOLEAN DEFAULT FALSE,
    has_startup BOOLEAN DEFAULT FALSE,
    primary_concern TEXT,              -- "job_search", "internship", "startup", "graduation", "travel"
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


-- Step 4: Conversations table (chat history)
-- Stores every message so the system remembers previous exchanges.
-- Also stores which document chunks were retrieved — this is your audit trail.
CREATE TABLE IF NOT EXISTS conversations (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    
    -- The message itself
    role TEXT NOT NULL,                -- "user" or "assistant"
    content TEXT NOT NULL,             -- the actual message text
    
    -- What was retrieved for this response (only for assistant messages)
    retrieved_chunk_ids BIGINT[],      -- array of document IDs that were used
    confidence_score FLOAT,            -- how well-grounded was this answer (0-1)
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- Step 5: Create indexes for fast search
-- 
-- WHY INDEXES MATTER:
-- Without indexes, every search scans every row in the table.
-- With 10,000 chunks that's slow. Indexes are like a book's index —
-- they let the database jump straight to the relevant rows.

-- Vector similarity index using IVFFlat
-- IVFFlat groups similar vectors into clusters, then only searches nearby clusters
-- lists = 100 means 100 clusters. Rule of thumb: sqrt(number_of_rows)
-- For 10,000 chunks, sqrt(10000) = 100. Adjust as your corpus grows.
CREATE INDEX IF NOT EXISTS idx_documents_embedding 
    ON documents 
    USING ivfflat (embedding vector_cosine_ops) 
    WITH (lists = 100);

-- Full-text search index for BM25-style keyword search
-- GIN = Generalized Inverted Index, optimized for text search
-- to_tsvector converts text into searchable tokens
CREATE INDEX IF NOT EXISTS idx_documents_text_search 
    ON documents 
    USING gin (to_tsvector('english', chunk_text));

-- Index for looking up conversations by user (you'll do this on every query)
CREATE INDEX IF NOT EXISTS idx_conversations_user_id 
    ON conversations (user_id, created_at DESC);


-- Step 6: Search functions
-- These are PostgreSQL functions you call from Python.
-- Having them in the database is faster than doing the logic in Python.

-- Vector similarity search function
-- Takes a query embedding and returns the most similar chunks
CREATE OR REPLACE FUNCTION match_documents(
    query_embedding VECTOR(1536),
    match_count INT DEFAULT 15
)
RETURNS TABLE (
    id BIGINT,
    source_name TEXT,
    source_url TEXT,
    page_number INTEGER,
    chunk_text TEXT,
    document_type TEXT,
    similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        d.id,
        d.source_name,
        d.source_url,
        d.page_number,
        d.chunk_text,
        d.document_type,
        -- Cosine similarity: 1 = identical, 0 = unrelated
        -- The <=> operator computes cosine distance, so we subtract from 1
        1 - (d.embedding <=> query_embedding) AS similarity
    FROM documents d
    ORDER BY d.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;


-- Keyword search function (BM25-style)
-- Uses PostgreSQL's built-in full-text search with ranking
CREATE OR REPLACE FUNCTION keyword_search(
    search_query TEXT,
    match_count INT DEFAULT 15
)
RETURNS TABLE (
    id BIGINT,
    source_name TEXT,
    source_url TEXT,
    page_number INTEGER,
    chunk_text TEXT,
    document_type TEXT,
    rank FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        d.id,
        d.source_name,
        d.source_url,
        d.page_number,
        d.chunk_text,
        d.document_type,
        -- ts_rank scores how well the document matches the query
        -- Weights: {D, C, B, A} priority — we weight all equally here
        ts_rank(
            to_tsvector('english', d.chunk_text),
            plainto_tsquery('english', search_query)
        ) AS rank
    FROM documents d
    WHERE to_tsvector('english', d.chunk_text) @@ plainto_tsquery('english', search_query)
    ORDER BY rank DESC
    LIMIT match_count;
END;
$$;
