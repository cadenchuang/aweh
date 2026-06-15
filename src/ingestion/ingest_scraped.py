"""
Ingest Scraped Web Content
===========================

Takes the JSON files produced by scrape_documents.py and ingests them
into Supabase with embeddings.

KEY DIFFERENCE FROM PDF INGESTION:
The scraped content already has section boundaries from the HTML headings.
We use these as natural chunk boundaries instead of splitting at arbitrary
token counts. This produces better chunks because each one is a complete
section about a single topic.

USAGE:
    python -m src.ingestion.ingest_scraped
"""

import os
import sys
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from openai import OpenAI
from supabase import create_client
import tiktoken

from src.config import (
    OPENAI_API_KEY,
    SUPABASE_URL,
    SUPABASE_SERVICE_KEY,
    EMBEDDING_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    PROCESSED_DATA_DIR,
)


def count_tokens(text):
    """Count tokens in a piece of text."""
    encoder = tiktoken.get_encoding("cl100k_base")
    return len(encoder.encode(text))


def sections_to_chunks(sections, source_name, source_url):
    """
    Converts scraped sections into chunks for embedding.

    STRATEGY:
    - If a section fits within CHUNK_SIZE tokens, keep it as one chunk.
      The section heading is prepended so the chunk has context.
    - If a section is too long, split it at sentence boundaries with overlap.
    - If a section is very short, merge it with the next section.

    This produces chunks where each one is a coherent piece of content
    about a single topic, which retrieves much better than arbitrary splits.
    """
    chunks = []
    chunk_index = 0
    buffer_heading = None
    buffer_text = ""

    for section in sections:
        # Prepend the heading to the section text
        # This is crucial — "Eligibility Requirements: You must have been
        # in F-1 status..." retrieves better than just "You must have been
        # in F-1 status..." without the heading context
        section_text = f"{section['heading']}\n\n{section['text']}"
        section_tokens = count_tokens(section_text)

        # Case 1: Section is very short — buffer it to merge with next section
        if section_tokens < 100:
            if buffer_text:
                buffer_text += f"\n\n{section_text}"
            else:
                buffer_heading = section["heading"]
                buffer_text = section_text
            continue

        # Flush any buffered short sections first
        if buffer_text:
            combined = buffer_text + f"\n\n{section_text}"
            if count_tokens(combined) <= CHUNK_SIZE:
                # Merged buffer + current section fits in one chunk
                section_text = combined
                section_tokens = count_tokens(section_text)
                buffer_text = ""
                buffer_heading = None
            else:
                # Buffer alone is a chunk
                chunks.append({
                    "chunk_text": buffer_text.strip(),
                    "source_name": source_name,
                    "source_url": source_url,
                    "page_number": None,
                    "section_heading": buffer_heading,
                    "chunk_index": chunk_index,
                })
                chunk_index += 1
                buffer_text = ""
                buffer_heading = None

        # Case 2: Section fits within CHUNK_SIZE — keep as one chunk
        if section_tokens <= CHUNK_SIZE:
            chunks.append({
                "chunk_text": section_text.strip(),
                "source_name": source_name,
                "source_url": source_url,
                "page_number": None,
                "section_heading": section["heading"],
                "chunk_index": chunk_index,
            })
            chunk_index += 1

        # Case 3: Section is too long — split at sentence boundaries
        else:
            sentences = section_text.replace(". ", ".\n").split("\n")
            current_chunk = ""

            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue

                combined = current_chunk + " " + sentence if current_chunk else sentence

                if count_tokens(combined) > CHUNK_SIZE and current_chunk:
                    # Save current chunk
                    chunks.append({
                        "chunk_text": current_chunk.strip(),
                        "source_name": source_name,
                        "source_url": source_url,
                        "page_number": None,
                        "section_heading": section["heading"],
                        "chunk_index": chunk_index,
                    })
                    chunk_index += 1

                    # Start new chunk with overlap
                    overlap_sentences = current_chunk.split(". ")[-2:]
                    current_chunk = ". ".join(overlap_sentences) + " " + sentence
                else:
                    current_chunk = combined

            # Don't forget the last chunk from a long section
            if current_chunk.strip():
                chunks.append({
                    "chunk_text": current_chunk.strip(),
                    "source_name": source_name,
                    "source_url": source_url,
                    "page_number": None,
                    "section_heading": section["heading"],
                    "chunk_index": chunk_index,
                })
                chunk_index += 1

    # Flush any remaining buffer
    if buffer_text:
        chunks.append({
            "chunk_text": buffer_text.strip(),
            "source_name": source_name,
            "source_url": source_url,
            "page_number": None,
            "section_heading": buffer_heading,
            "chunk_index": chunk_index,
        })

    return chunks


def generate_embeddings(chunks):
    """Generate embeddings for all chunks using OpenAI."""
    client = OpenAI(api_key=OPENAI_API_KEY)

    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [chunk["chunk_text"] for chunk in batch]

        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=texts,
        )

        for j, embedding_data in enumerate(response.data):
            chunks[i + j]["embedding"] = embedding_data.embedding

        print(f"  Embedded batch {i // batch_size + 1}/{(len(chunks) - 1) // batch_size + 1}")

    return chunks


def store_in_supabase(chunks, document_type):
    """Store chunks with embeddings in Supabase."""
    supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

    batch_size = 50
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]

        rows = []
        for chunk in batch:
            rows.append({
                "source_name": chunk["source_name"],
                "source_url": chunk["source_url"],
                "page_number": chunk.get("page_number"),
                "chunk_text": chunk["chunk_text"],
                "chunk_index": chunk["chunk_index"],
                "document_type": document_type,
                "embedding": chunk["embedding"],
            })

        supabase.table("documents").insert(rows).execute()
        print(f"  Stored batch {i // batch_size + 1}/{(len(chunks) - 1) // batch_size + 1}")


def ingest_scraped():
    """Main function. Processes all scraped JSON files in data/processed/."""
    print("=" * 60)
    print("F1 VISA ASSISTANT — INGEST SCRAPED CONTENT")
    print("=" * 60)

    processed_dir = PROCESSED_DATA_DIR
    files_processed = 0

    # Find all JSON files in processed directory
    if not os.path.exists(processed_dir):
        print(f"⚠ No processed directory found at {processed_dir}")
        print("  Run the scraper first: python -m src.ingestion.scrape_documents")
        return

    json_files = [f for f in os.listdir(processed_dir) if f.endswith(".json")]

    if not json_files:
        print(f"⚠ No JSON files found in {processed_dir}")
        print("  Run the scraper first: python -m src.ingestion.scrape_documents")
        return

    for filename in json_files:
        filepath = os.path.join(processed_dir, filename)

        print(f"\n{'─' * 60}")

        # Load the scraped data
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        print(f"Processing: {data['source_name']}")
        print(f"URL: {data['url']}")
        print(f"Sections: {data['num_sections']}")
        print(f"{'─' * 60}")

        # Convert sections to chunks
        print("→ Creating chunks from sections...")
        chunks = sections_to_chunks(
            data["sections"],
            data["source_name"],
            data["url"],
        )

        if not chunks:
            print("  ⚠ No chunks created")
            continue

        avg_tokens = sum(count_tokens(c["chunk_text"]) for c in chunks) // len(chunks)
        print(f"  Created {len(chunks)} chunks (avg {avg_tokens} tokens)")

        # Generate embeddings
        print("→ Generating embeddings...")
        chunks = generate_embeddings(chunks)

        # Store in Supabase
        print("→ Storing in Supabase...")
        store_in_supabase(chunks, data["document_type"])

        files_processed += 1
        print(f"✓ Done — {len(chunks)} chunks stored")

    print(f"\n{'=' * 60}")
    print(f"COMPLETE: {files_processed} documents ingested")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    ingest_scraped()