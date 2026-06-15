"""
Document Ingestion Pipeline
============================

This script takes raw immigration documents (PDFs) and prepares them
for retrieval. It's a four-step pipeline:

    PDF → Extract text → Split into chunks → Generate embeddings → Store in Supabase

WHY THIS IS THE MOST IMPORTANT CODE IN THE PROJECT:
If your chunks are bad, your retrieval is bad. If your retrieval is bad,
Claude gets the wrong context and gives wrong answers. No amount of prompt
engineering fixes bad retrieval. Get this right first.

USAGE:
    python -m src.ingestion.ingest_documents

PREREQUISITES:
    1. Download PDFs into data/raw/
    2. Set up .env with your API keys
    3. Run schema.sql in Supabase SQL editor
"""

import os
import json
import fitz  # PyMuPDF — the library is called 'fitz' for historical reasons
from openai import OpenAI
from supabase import create_client
import tiktoken

# Import our centralized config
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.config import (
    OPENAI_API_KEY,
    SUPABASE_URL,
    SUPABASE_SERVICE_KEY,
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    RAW_DATA_DIR,
)


# ============================================================
# STEP 1: Extract text from PDFs
# ============================================================

def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    """
    Opens a PDF and extracts text from every page.
    
    Returns a list of dicts, one per page:
    [
        {"page": 1, "text": "The full text of page 1..."},
        {"page": 2, "text": "The full text of page 2..."},
    ]
    
    WHY PAGE-LEVEL EXTRACTION:
    We keep track of which page each piece of text came from so we can
    cite it later. "According to USCIS Policy Manual, page 14" is much
    more useful than "according to the USCIS Policy Manual" with no location.
    """
    doc = fitz.open(pdf_path)
    pages = []
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        
        # Skip pages with very little text (headers, footers, blank pages)
        if len(text.strip()) > 50:
            pages.append({
                "page": page_num + 1,  # 1-indexed for human readability
                "text": text.strip()
            })
    
    doc.close()
    print(f"  Extracted {len(pages)} pages from {os.path.basename(pdf_path)}")
    return pages


# ============================================================
# STEP 2: Chunk text into retrievable pieces
# ============================================================

def count_tokens(text: str) -> int:
    """
    Counts how many tokens a piece of text contains.
    
    WHY TOKENS NOT CHARACTERS:
    LLMs think in tokens, not characters. "immigration" is 1 token.
    "I-983" is 3 tokens. If you chunk by character count, your chunks
    will have wildly inconsistent token counts, which wastes context
    window space or cuts off important content.
    
    We use tiktoken, which is the same tokenizer OpenAI's models use.
    """
    encoder = tiktoken.get_encoding("cl100k_base")
    return len(encoder.encode(text))


def chunk_by_sections(pages: list[dict], source_name: str) -> list[dict]:
    """
    Splits extracted page text into chunks based on natural section boundaries.
    
    This is SEMANTIC CHUNKING — we split at paragraph and section breaks
    rather than at arbitrary token counts. This preserves the meaning of
    each chunk because a regulation or policy statement stays together.
    
    The algorithm:
    1. Split each page's text into paragraphs (double newlines)
    2. Accumulate paragraphs into a chunk until we hit CHUNK_SIZE tokens
    3. When we'd exceed CHUNK_SIZE, start a new chunk
    4. Include CHUNK_OVERLAP tokens from the end of the previous chunk
       at the start of the new one (so we don't lose context at boundaries)
    
    Returns a list of chunk dicts with full metadata:
    [
        {
            "chunk_text": "The actual text...",
            "source_name": "USCIS Policy Manual Vol 2 Ch 3",
            "page_number": 14,
            "chunk_index": 0,
        },
        ...
    ]
    """
    chunks = []
    current_chunk_text = ""
    current_chunk_page = None
    chunk_index = 0
    
    for page_data in pages:
        # Split page into paragraphs at double newlines
        paragraphs = page_data["text"].split("\n\n")
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            # Check if adding this paragraph would exceed our chunk size
            combined = current_chunk_text + "\n\n" + paragraph if current_chunk_text else paragraph
            
            if count_tokens(combined) > CHUNK_SIZE and current_chunk_text:
                # Current chunk is full — save it
                chunks.append({
                    "chunk_text": current_chunk_text.strip(),
                    "source_name": source_name,
                    "page_number": current_chunk_page,
                    "chunk_index": chunk_index,
                })
                chunk_index += 1
                
                # Start new chunk with overlap from the end of the previous chunk
                # We take the last CHUNK_OVERLAP tokens worth of text
                overlap_text = get_overlap_text(current_chunk_text, CHUNK_OVERLAP)
                current_chunk_text = overlap_text + "\n\n" + paragraph
                current_chunk_page = page_data["page"]
            else:
                # Add paragraph to current chunk
                current_chunk_text = combined
                if current_chunk_page is None:
                    current_chunk_page = page_data["page"]
    
    # Don't forget the last chunk
    if current_chunk_text.strip():
        chunks.append({
            "chunk_text": current_chunk_text.strip(),
            "source_name": source_name,
            "page_number": current_chunk_page,
            "chunk_index": chunk_index,
        })
    
    print(f"  Split into {len(chunks)} chunks (avg {sum(count_tokens(c['chunk_text']) for c in chunks) // max(len(chunks), 1)} tokens each)")
    return chunks


def get_overlap_text(text: str, overlap_tokens: int) -> str:
    """
    Returns approximately the last `overlap_tokens` tokens of text.
    
    Used to create overlap between consecutive chunks so that
    sentences at chunk boundaries aren't cut off.
    """
    encoder = tiktoken.get_encoding("cl100k_base")
    tokens = encoder.encode(text)
    
    if len(tokens) <= overlap_tokens:
        return text
    
    # Take the last overlap_tokens tokens and decode back to text
    overlap_token_ids = tokens[-overlap_tokens:]
    return encoder.decode(overlap_token_ids)


# ============================================================
# STEP 3: Generate embeddings
# ============================================================

def generate_embeddings(chunks: list[dict]) -> list[dict]:
    """
    Converts each chunk's text into a vector (list of 1536 numbers)
    using OpenAI's embedding model.
    
    WHY OPENAI FOR EMBEDDINGS AND CLAUDE FOR GENERATION:
    You can mix and match. OpenAI's embedding model is cheap ($0.02/1M tokens)
    and high quality. Claude is better at reasoning and generation.
    Use the best tool for each job.
    
    We batch the API calls because sending 500 individual requests is slow.
    OpenAI's API accepts up to 2048 texts in one batch.
    """
    client = OpenAI(api_key=OPENAI_API_KEY)
    
    # Process in batches of 100 (safe batch size)
    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [chunk["chunk_text"] for chunk in batch]
        
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=texts,
        )
        
        # Attach the embedding vector to each chunk
        for j, embedding_data in enumerate(response.data):
            chunks[i + j]["embedding"] = embedding_data.embedding
        
        print(f"  Embedded batch {i // batch_size + 1}/{(len(chunks) - 1) // batch_size + 1}")
    
    return chunks


# ============================================================
# STEP 4: Store in Supabase
# ============================================================

def store_in_supabase(chunks: list[dict], document_type: str, source_url: str = None):
    """
    Stores all chunks with their embeddings and metadata in Supabase.
    
    Each chunk becomes one row in the documents table.
    The embedding is stored as a vector type, which Supabase/pgvector
    can search using cosine similarity.
    """
    supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    
    # Insert in batches to avoid request size limits
    batch_size = 50
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        
        rows = []
        for chunk in batch:
            rows.append({
                "source_name": chunk["source_name"],
                "source_url": source_url,
                "page_number": chunk["page_number"],
                "chunk_text": chunk["chunk_text"],
                "chunk_index": chunk["chunk_index"],
                "document_type": document_type,
                "embedding": chunk["embedding"],
            })
        
        supabase.table("documents").insert(rows).execute()
        print(f"  Stored batch {i // batch_size + 1}/{(len(chunks) - 1) // batch_size + 1}")


# ============================================================
# MAIN: Run the full pipeline
# ============================================================

# This maps each PDF filename to its metadata.
# When you download a PDF, add an entry here.
# The key is the filename in data/raw/, the value describes the document.

DOCUMENT_REGISTRY = {
    # -- TIER 1: Core F-1 documents (add these first) --
    # 
    # Download instructions:
    # 1. USCIS Policy Manual - F-1 Students:
    #    Go to https://www.uscis.gov/policy-manual/volume-2
    #    Navigate to Part F (Students) and save as PDF
    #    Or use your browser's Print → Save as PDF on each chapter
    #
    # 2. 8 CFR 214.2(f) - F-1 Student Regulations:
    #    Go to https://www.ecfr.gov/current/title-8/chapter-I/subchapter-B/part-214/subpart-A/section-214.2
    #    Print → Save as PDF
    #
    # 3. SEVP Policy Guidance:
    #    Go to https://www.ice.gov/sevis/schools/resource
    #    Download the relevant guidance PDFs
    #
    # 4. OPT/STEM OPT Fact Sheets:
    #    Go to https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors
    #    Save fact sheets as PDF
    
    "uscis_policy_manual_f1.pdf": {
        "source_name": "USCIS Policy Manual - Volume 2: Nonimmigrants, Part F: Students",
        "document_type": "policy_manual",
        "source_url": "https://www.uscis.gov/policy-manual/volume-2-part-f",
    },
    "8cfr_214_2f.pdf": {
        "source_name": "8 CFR 214.2(f) - Students in Colleges and Universities",
        "document_type": "cfr",
        "source_url": "https://www.ecfr.gov/current/title-8/section-214.2",
    },
    "sevp_opt_guidance.pdf": {
        "source_name": "SEVP Policy Guidance - Optional Practical Training",
        "document_type": "sevp_guidance",
        "source_url": "https://www.ice.gov/sevis/schools/resource",
    },
    "sevp_cpt_guidance.pdf": {
        "source_name": "SEVP Policy Guidance - Curricular Practical Training",
        "document_type": "sevp_guidance",
        "source_url": "https://www.ice.gov/sevis/schools/resource",
    },
    "opt_fact_sheet.pdf": {
        "source_name": "USCIS Fact Sheet - Optional Practical Training",
        "document_type": "fact_sheet",
        "source_url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors",
    },
    "stem_opt_fact_sheet.pdf": {
        "source_name": "USCIS Fact Sheet - STEM OPT Extension",
        "document_type": "fact_sheet",
        "source_url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors",
    },
    "i20_instructions.pdf": {
        "source_name": "Form I-20 Instructions - Certificate of Eligibility",
        "document_type": "form_instructions",
        "source_url": "https://www.uscis.gov/i-20",
    },
}


def ingest_all_documents():
    """
    Main function. Processes every PDF listed in DOCUMENT_REGISTRY
    that exists in the data/raw/ directory.
    """
    print("=" * 60)
    print("F1 VISA ASSISTANT — DOCUMENT INGESTION")
    print("=" * 60)
    
    raw_dir = RAW_DATA_DIR
    files_processed = 0
    
    for filename, metadata in DOCUMENT_REGISTRY.items():
        filepath = os.path.join(raw_dir, filename)
        
        if not os.path.exists(filepath):
            print(f"\n⚠  {filename} not found in {raw_dir}/ — skipping")
            print(f"   Download from: {metadata['source_url']}")
            continue
        
        print(f"\n{'─' * 60}")
        print(f"Processing: {metadata['source_name']}")
        print(f"{'─' * 60}")
        
        # Step 1: Extract text from PDF
        print("→ Extracting text...")
        pages = extract_text_from_pdf(filepath)
        
        if not pages:
            print("  ⚠ No text extracted — PDF may be scanned/image-based")
            continue
        
        # Step 2: Chunk the text
        print("→ Chunking...")
        chunks = chunk_by_sections(pages, metadata["source_name"])
        
        # Step 3: Generate embeddings
        print("→ Generating embeddings...")
        chunks = generate_embeddings(chunks)
        
        # Step 4: Store in Supabase
        print("→ Storing in Supabase...")
        store_in_supabase(
            chunks,
            document_type=metadata["document_type"],
            source_url=metadata.get("source_url"),
        )
        
        files_processed += 1
        print(f"✓ Done — {len(chunks)} chunks stored")
    
    print(f"\n{'=' * 60}")
    print(f"COMPLETE: {files_processed} documents processed")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    ingest_all_documents()
