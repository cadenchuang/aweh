"""
Configuration for the F1 Visa Assistant.

WHY THIS FILE EXISTS:
Every number in your system — chunk size, overlap, how many results to retrieve —
is a decision that affects quality. Putting them all here means:
1. You can experiment by changing one number and re-running
2. In interviews you can say "I tuned chunk_size from 512 to 768 because..."
3. Nothing is hardcoded deep in your code where you'd forget about it
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


# --- API Keys ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")


# --- LLM Settings ---
# Claude model for generating answers
LLM_MODEL = "claude-sonnet-4-6"
# Max tokens Claude can generate in a response
LLM_MAX_TOKENS = 2048


# --- Embedding Settings ---
# OpenAI's smallest and cheapest embedding model
# It converts text into a vector of 1536 numbers
# "small" is fine for this corpus size — "large" costs 5x more with marginal improvement
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536


# --- Chunking Settings ---
# How many tokens per chunk. 512 is a good starting point.
# Too small (128): loses context, chunks are sentence fragments
# Too large (2048): retrieval becomes imprecise, pulls in irrelevant text
# 512 is the sweet spot for policy documents — roughly one full paragraph or regulation section
CHUNK_SIZE = 512

# How many tokens of overlap between consecutive chunks.
# This prevents losing context at chunk boundaries.
# Example: if a regulation says "Students must... [chunk break] ...complete 12 months"
# The overlap means both chunks contain the full sentence.
# 100 tokens is ~20% overlap at chunk_size=512, which is standard.
CHUNK_OVERLAP = 100


# --- Retrieval Settings ---
# How many results each search method returns before merging
VECTOR_SEARCH_TOP_K = 15
BM25_SEARCH_TOP_K = 15

# How many chunks to keep after reranking
# These are the chunks Claude actually sees
# 5 is enough to cover a complex question without overwhelming the context
RERANK_TOP_K = 5

# Minimum relevance score from reranker (0-1) to include a chunk
# Below this, the chunk probably isn't relevant enough to trust
RERANK_THRESHOLD = 0.25


# --- Conversation Memory ---
# How many previous exchanges to include in the prompt
# Too many: wastes tokens, can confuse Claude with old context
# Too few: loses thread of multi-turn conversations
MEMORY_WINDOW = 5


# --- Paths ---
RAW_DATA_DIR = "data/raw"
PROCESSED_DATA_DIR = "data/processed"
EVAL_DATA_DIR = "data/eval"
