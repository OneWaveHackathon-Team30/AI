from sentence_transformers import SentenceTransformer
import numpy as np
from typing import Optional
from src.storage.meta_db import MetaDB
from src.storage.vector_index import VectorIndex
from src.config import settings
from src.models.schemas import Citation


class Retriever:
    def __init__(
        self,
        meta_db: Optional[MetaDB] = None,
        vector_index: Optional[VectorIndex] = None,
        embed_model: Optional[SentenceTransformer] = None,
    ):
        self.meta_db = meta_db or MetaDB()
        self.vector_index = vector_index or VectorIndex()
        
        if embed_model is None:
            self.embed_model = SentenceTransformer(settings.embedding_model)
        else:
            self.embed_model = embed_model

    def retrieve(
        self,
        query: str,
        top_k: int = None,
        stack_filter: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Query text
            top_k: Number of results (default from settings)
            stack_filter: Optional list of keywords to filter by
            
        Returns:
            List of chunk dicts with metadata and citations
        """
        top_k = top_k or settings.top_k
        
        # Embed query
        query_embedding = self.embed_model.encode([query])
        query_embedding = np.array(query_embedding)
        
        # Search vector index
        chunk_ids, distances = self.vector_index.search(query_embedding, k=top_k * 2)
        
        if not chunk_ids:
            return []
        
        # Fetch chunk metadata
        results = []
        for chunk_id, distance in zip(chunk_ids, distances):
            chunk_data = self.meta_db.get_chunk(chunk_id)
            if chunk_data:
                chunk_data["distance"] = float(distance)
                chunk_data["relevance_score"] = 1.0 / (1.0 + float(distance))
                results.append(chunk_data)
        
        # Optional: Filter by stack keywords
        if stack_filter:
            results = self._filter_by_keywords(results, stack_filter)
        
        # Return top_k after filtering
        return results[:top_k]

    def _filter_by_keywords(self, results: list[dict], keywords: list[str]) -> list[dict]:
        """Filter results by checking if any keyword appears in chunk text"""
        keywords_lower = [k.lower() for k in keywords]
        filtered = []
        
        for result in results:
            text_lower = result["chunk_text"].lower()
            if any(kw in text_lower for kw in keywords_lower):
                filtered.append(result)
        
        return filtered

    def build_citations(self, chunks: list[dict]) -> list[Citation]:
        """
        Build Citation objects from retrieved chunks.
        Deduplicate by source document.
        """
        seen_urls = {}
        citations = []
        
        for chunk in chunks:
            url = chunk["url"]
            
            if url in seen_urls:
                # Update used_for if this chunk adds new context
                existing = seen_urls[url]
                if chunk.get("section_heading"):
                    existing.used_for += f", {chunk['section_heading']}"
            else:
                citation = Citation(
                    company=chunk["company"],
                    title=chunk["title"],
                    url=url,
                    published_at=chunk["published_at"] if chunk.get("published_at") else None,
                    used_for=chunk.get("section_heading") or "context",
                )
                citations.append(citation)
                seen_urls[url] = citation
        
        return citations

    def retrieve_with_citations(
        self,
        query: str,
        top_k: int = None,
        stack_filter: Optional[list[str]] = None,
    ) -> tuple[list[dict], list[Citation]]:
        """
        Retrieve chunks and build citations in one call.
        
        Returns:
            (chunks, citations)
        """
        chunks = self.retrieve(query, top_k, stack_filter)
        citations = self.build_citations(chunks)
        return chunks, citations
