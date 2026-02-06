#!/usr/bin/env python3
"""
Ingest pipeline CLI

Usage:
    python -m src.ingest --seed_urls seeds.txt
    python -m src.ingest --url https://aws.amazon.com/blogs/...
"""

import argparse
import sys
import uuid
from pathlib import Path
from src.ingest.crawl import crawl_url
from src.ingest.extract import extract_main_content, extract_headings, clean_text
from src.ingest.chunk import chunk_document
from src.storage.meta_db import MetaDB
from src.storage.vector_index import VectorIndex
from sentence_transformers import SentenceTransformer
import numpy as np


def load_embedding_model():
    """Load sentence transformer model for embeddings"""
    from src.config import settings
    print(f"Loading embedding model: {settings.embedding_model}")
    return SentenceTransformer(settings.embedding_model)


def process_url(url: str, meta_db: MetaDB, vector_index: VectorIndex, embed_model: SentenceTransformer):
    """Process a single URL through the full pipeline"""
    print(f"\n{'='*60}")
    print(f"Processing: {url}")
    print(f"{'='*60}")
    
    # Step 1: Crawl
    print("→ Crawling...")
    try:
        crawl_result = crawl_url(url)
    except Exception as e:
        print(f"✗ Crawl failed: {e}")
        return False
    
    # Check for duplicates
    if meta_db.document_exists(crawl_result["content_hash"]):
        print(f"✓ Document already exists (duplicate hash), skipping")
        return True
    
    # Step 2: Extract
    print("→ Extracting content...")
    try:
        content = extract_main_content(crawl_result["html"])
        content = clean_text(content)
        headings = extract_headings(crawl_result["html"])
        
        if len(content) < 200:
            print(f"✗ Content too short ({len(content)} chars), skipping")
            return False
        
        print(f"  Extracted {len(content)} chars, {len(headings)} headings")
    except Exception as e:
        print(f"✗ Extraction failed: {e}")
        return False
    
    # Step 3: Chunk
    print("→ Chunking...")
    try:
        chunks = chunk_document(content, headings)
        print(f"  Created {len(chunks)} chunks")
    except Exception as e:
        print(f"✗ Chunking failed: {e}")
        return False
    
    # Step 4: Store metadata
    print("→ Storing metadata...")
    doc_id = str(uuid.uuid4())
    try:
        meta_db.insert_document(
            doc_id=doc_id,
            company=crawl_result["company"],
            domain=crawl_result["domain"],
            url=crawl_result["url"],
            title=crawl_result["title"],
            content_hash=crawl_result["content_hash"],
            fetched_at=crawl_result["fetched_at"],
            published_at=crawl_result["published_at"],
            tags=crawl_result["tags"],
        )
        
        for chunk in chunks:
            meta_db.insert_chunk(
                chunk_id=chunk["chunk_id"],
                doc_id=doc_id,
                chunk_text=chunk["chunk_text"],
                chunk_index=chunk["chunk_index"],
                section_heading=chunk.get("section_heading"),
            )
        
        print(f"  Stored doc_id: {doc_id[:8]}...")
    except Exception as e:
        print(f"✗ Metadata storage failed: {e}")
        return False
    
    # Step 5: Embed and index
    print("→ Embedding chunks...")
    try:
        chunk_texts = [c["chunk_text"] for c in chunks]
        embeddings = embed_model.encode(chunk_texts, show_progress_bar=False)
        embeddings = np.array(embeddings)
        
        chunk_ids = [c["chunk_id"] for c in chunks]
        vector_index.add_vectors(embeddings, chunk_ids)
        
        print(f"  Indexed {len(chunks)} vectors")
    except Exception as e:
        print(f"✗ Embedding/indexing failed: {e}")
        return False
    
    print(f"✓ Successfully processed {url}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Ingest documents into RAG system")
    parser.add_argument("--seed_urls", type=str, help="Path to file with URLs (one per line)")
    parser.add_argument("--url", type=str, help="Single URL to process")
    
    args = parser.parse_args()
    
    if not args.seed_urls and not args.url:
        parser.error("Must provide either --seed_urls or --url")
    
    # Initialize components
    print("Initializing storage...")
    meta_db = MetaDB()
    vector_index = VectorIndex()
    
    print("Loading embedding model...")
    embed_model = load_embedding_model()
    
    # Collect URLs
    urls = []
    if args.url:
        urls = [args.url]
    elif args.seed_urls:
        seed_file = Path(args.seed_urls)
        if not seed_file.exists():
            print(f"Error: File not found: {args.seed_urls}")
            sys.exit(1)
        
        with open(seed_file, "r") as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    
    if not urls:
        print("No URLs to process")
        sys.exit(1)
    
    print(f"\nFound {len(urls)} URLs to process\n")
    
    # Process each URL
    success_count = 0
    for url in urls:
        if process_url(url, meta_db, vector_index, embed_model):
            success_count += 1
    
    # Save index
    print("\n" + "="*60)
    print("Saving vector index...")
    vector_index.save()
    
    # Print stats
    stats = meta_db.get_stats()
    print(f"\n{'='*60}")
    print("Ingest complete!")
    print(f"  Processed: {success_count}/{len(urls)} URLs")
    print(f"  Total documents: {stats['document_count']}")
    print(f"  Total chunks: {stats['chunk_count']}")
    print(f"  Vector index size: {vector_index.get_size()}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
