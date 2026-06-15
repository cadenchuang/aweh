"""
Hybrid Retrieval Pipeline
==========================

This is the engine that finds the right document chunks for any question.
It combines three search methods:

    1. Vector search (semantic similarity)
    2. Keyword search (BM25-style exact matching)
    3. Reranking (AI-powered relevance scoring)

WHY THREE LAYERS:
Vector search alone misses specific terms like "I-983" or "8 CFR 214.2(f)".
Keyword search alone misses when users say "can I work" but docs say 
"employment authorization." The reranker catches false positives from both.

USAGE:
    from src.retrieval.hybrid_retriever import HybridRetriever
    
    retriever = HybridRetriever()
    results = retriever.retrieve("Can I work on my startup while on OPT?")
"""

import cohere
from openai import OpenAI
from supabase import create_client

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.config import (
    OPENAI_API_KEY,
    COHERE_API_KEY,
    SUPABASE_URL,
    SUPABASE_SERVICE_KEY,
    EMBEDDING_MODEL,
    VECTOR_SEARCH_TOP_K,
    BM25_SEARCH_TOP_K,
    RERANK_TOP_K,
    RERANK_THRESHOLD,
)


class HybridRetriever:
    """
    The main retrieval class. Initialize once, call retrieve() for every query.
    """
    
    def __init__(self):
        self.openai_client = OpenAI(api_key=OPENAI_API_KEY)
        self.cohere_client = cohere.Client(api_key=COHERE_API_KEY)
        self.supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    
    
    def retrieve(self, query: str, top_k: int = RERANK_TOP_K) -> list[dict]:
        """
        Main entry point. Takes a natural language query, returns the most
        relevant document chunks with metadata and relevance scores.
        
        Args:
            query: The user's question (or the rewritten query from the profile agent)
            top_k: How many final chunks to return after reranking
            
        Returns:
            List of chunk dicts, sorted by relevance:
            [
                {
                    "id": 42,
                    "chunk_text": "F-1 students are eligible for...",
                    "source_name": "USCIS Policy Manual...",
                    "source_url": "https://...",
                    "page_number": 14,
                    "relevance_score": 0.94,
                },
                ...
            ]
        """
        # Step 1: Run both search methods in parallel
        vector_results = self._vector_search(query)
        keyword_results = self._keyword_search(query)
        
        # Step 2: Merge results using reciprocal rank fusion
        merged = self._reciprocal_rank_fusion(vector_results, keyword_results)
        
        # Step 3: Rerank the merged results
        reranked = self._rerank(query, merged, top_k)
        
        return reranked
    
    
    def _vector_search(self, query: str) -> list[dict]:
        """
        Converts the query into a vector and finds the most similar chunks.
        
        HOW IT WORKS:
        1. Send the query text to OpenAI's embedding model
        2. Get back a vector (list of 1536 numbers)
        3. Ask Supabase to find chunks whose vectors are closest
        
        "Closest" means highest cosine similarity — two vectors pointing
        in the same direction in 1536-dimensional space.
        """
        # Generate query embedding
        response = self.openai_client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=query,
        )
        query_embedding = response.data[0].embedding
        
        # Call our Supabase function (defined in schema.sql)
        result = self.supabase.rpc(
            "match_documents",
            {
                "query_embedding": query_embedding,
                "match_count": VECTOR_SEARCH_TOP_K,
            }
        ).execute()
        
        return [
            {
                "id": row["id"],
                "chunk_text": row["chunk_text"],
                "source_name": row["source_name"],
                "source_url": row["source_url"],
                "page_number": row["page_number"],
                "document_type": row["document_type"],
                "score": row["similarity"],
                "search_method": "vector",
            }
            for row in result.data
        ]
    
    
    def _keyword_search(self, query: str) -> list[dict]:
        """
        Finds chunks that contain the same keywords as the query.
        
        HOW IT WORKS:
        Uses PostgreSQL's built-in full-text search (ts_rank).
        This is similar to BM25 — it scores documents based on:
        - How many query terms appear in the chunk
        - How rare those terms are (rare terms matter more)
        - How frequently they appear in the chunk
        
        This catches things vector search misses — specific form numbers
        like "I-983", regulation citations like "8 CFR 214.2(f)", and
        exact acronyms like "STEM OPT" or "CPT".
        """
        result = self.supabase.rpc(
            "keyword_search",
            {
                "search_query": query,
                "match_count": BM25_SEARCH_TOP_K,
            }
        ).execute()
        
        return [
            {
                "id": row["id"],
                "chunk_text": row["chunk_text"],
                "source_name": row["source_name"],
                "source_url": row["source_url"],
                "page_number": row["page_number"],
                "document_type": row["document_type"],
                "score": row["rank"],
                "search_method": "keyword",
            }
            for row in result.data
        ]
    
    
    def _reciprocal_rank_fusion(
        self,
        vector_results: list[dict],
        keyword_results: list[dict],
        k: int = 60,
    ) -> list[dict]:
        """
        Merges results from vector and keyword search into one ranked list.
        
        WHY NOT JUST COMBINE SCORES DIRECTLY:
        Vector similarity scores (0 to 1) and BM25 scores (0 to infinity)
        are on completely different scales. You can't just average them.
        
        Reciprocal Rank Fusion (RRF) solves this by only looking at RANK
        POSITION, not the raw scores. The formula for each document is:
        
            RRF_score = 1/(k + rank_in_vector) + 1/(k + rank_in_keyword)
        
        Where k=60 is a constant that prevents top-ranked results from
        dominating too heavily. This is the same algorithm used by 
        Elasticsearch and most production search systems.
        
        A document that's ranked #1 in both lists gets the highest score.
        A document that's ranked #1 in one but absent from the other
        still gets a decent score. This naturally handles the case where
        vector and keyword search find different (but both relevant) chunks.
        """
        # Build a map of document ID → combined RRF score
        rrf_scores = {}
        doc_data = {}  # Store the full document data for each ID
        
        # Score vector search results by their rank position
        for rank, doc in enumerate(vector_results):
            doc_id = doc["id"]
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank + 1)
            doc_data[doc_id] = doc
        
        # Score keyword search results by their rank position
        for rank, doc in enumerate(keyword_results):
            doc_id = doc["id"]
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank + 1)
            doc_data[doc_id] = doc
        
        # Sort by combined RRF score (highest first)
        sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
        
        # Return the top results with their RRF scores
        merged = []
        for doc_id in sorted_ids[:20]:  # Keep top 20 for reranking
            doc = doc_data[doc_id]
            doc["rrf_score"] = rrf_scores[doc_id]
            merged.append(doc)
        
        return merged
    
    
    def _rerank(self, query: str, documents: list[dict], top_k: int) -> list[dict]:
        """
        Uses Cohere's reranker to re-score the merged results for actual relevance.
        
        HOW IT WORKS:
        The reranker is a cross-encoder model — it reads the query AND each
        document together and scores how relevant the document is to the query.
        This is fundamentally different from embedding similarity:
        
        - Embedding similarity: encode query and document SEPARATELY, compare vectors
        - Cross-encoder reranking: encode query and document TOGETHER, score directly
        
        The cross-encoder is more accurate because it can see the relationship
        between query and document words directly. But it's too slow to run
        against your entire corpus (thousands of chunks). That's why we use
        the fast but less accurate methods (vector + keyword) to narrow down
        to 20 candidates, then use the slow but accurate reranker on just those 20.
        
        This two-stage approach (fast recall → precise reranking) is how
        every production search system works, from Google to Perplexity.
        """
        if not documents:
            return []
        
        # Prepare documents for Cohere reranker
        doc_texts = [doc["chunk_text"] for doc in documents]
        
        # Call Cohere's rerank API
        response = self.cohere_client.rerank(
            model="rerank-english-v3.0",
            query=query,
            documents=doc_texts,
            top_n=top_k,
        )
        
        # Build the final results with relevance scores
        reranked = []
        for result in response.results:
            if result.relevance_score >= RERANK_THRESHOLD:
                doc = documents[result.index]
                reranked.append({
                    "id": doc["id"],
                    "chunk_text": doc["chunk_text"],
                    "source_name": doc["source_name"],
                    "source_url": doc["source_url"],
                    "page_number": doc["page_number"],
                    "relevance_score": result.relevance_score,
                })
        
        return reranked


# ============================================================
# Debug mode: test retrieval quality manually
# ============================================================

def debug_retrieve(query: str):
    """
    Run this to see exactly what gets retrieved for any query.
    
    This is your most important debugging tool. Before you ever touch
    the prompt or the agent logic, check what's being retrieved.
    Bad answers are almost always a retrieval problem, not an LLM problem.
    
    USAGE:
        python -m src.retrieval.hybrid_retriever "Can I work on my startup while on OPT?"
    """
    retriever = HybridRetriever()
    results = retriever.retrieve(query)
    
    print(f"\nQuery: {query}")
    print(f"{'=' * 60}")
    
    for i, result in enumerate(results):
        print(f"\n--- Result {i + 1} (relevance: {result['relevance_score']:.3f}) ---")
        print(f"Source: {result['source_name']}, Page {result['page_number']}")
        print(f"Text: {result['chunk_text'][:200]}...")
    
    if not results:
        print("\n⚠ No results found. Check that documents are ingested.")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        debug_retrieve(" ".join(sys.argv[1:]))
    else:
        debug_retrieve("Can I work on my startup while on F-1 OPT?")
