import uuid
from typing import Optional
from src.config import settings


def split_into_chunks(
    text: str,
    min_size: int = None,
    max_size: int = None,
    headings: list[tuple[int, str]] = None,
) -> list[dict]:
    """
    Split text into chunks with smart boundary detection.
    
    Args:
        text: Full document text
        min_size: Minimum chunk size in characters (default from settings)
        max_size: Maximum chunk size in characters (default from settings)
        headings: Optional list of (level, text) heading tuples
        
    Returns:
        List of chunk dicts with {chunk_text, chunk_index, section_heading}
    """
    min_size = min_size or settings.chunk_min_size
    max_size = max_size or settings.chunk_max_size
    
    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = []
    current_size = 0
    current_heading = None
    
    # Build heading index for context
    heading_texts = {h[1] for h in headings} if headings else set()
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # Check if this paragraph is a heading
        if para in heading_texts:
            # If we have accumulated text, finalize current chunk
            if current_chunk:
                chunk_text = "\n\n".join(current_chunk)
                if len(chunk_text) >= min_size:
                    chunks.append({
                        "chunk_text": chunk_text,
                        "section_heading": current_heading,
                    })
                    current_chunk = []
                    current_size = 0
            
            current_heading = para
            continue
        
        para_size = len(para)
        
        # If adding this paragraph exceeds max_size, finalize current chunk
        if current_size + para_size > max_size and current_chunk:
            chunk_text = "\n\n".join(current_chunk)
            chunks.append({
                "chunk_text": chunk_text,
                "section_heading": current_heading,
            })
            current_chunk = []
            current_size = 0
        
        current_chunk.append(para)
        current_size += para_size
    
    # Add final chunk
    if current_chunk:
        chunk_text = "\n\n".join(current_chunk)
        chunks.append({
            "chunk_text": chunk_text,
            "section_heading": current_heading,
        })
    
    # Merge chunks that are too small
    chunks = _merge_small_chunks(chunks, min_size)
    
    # Add chunk indices and IDs
    for idx, chunk in enumerate(chunks):
        chunk["chunk_index"] = idx
        chunk["chunk_id"] = str(uuid.uuid4())
    
    return chunks


def _merge_small_chunks(chunks: list[dict], min_size: int) -> list[dict]:
    """Merge consecutive chunks that are smaller than min_size"""
    if not chunks:
        return []
    
    merged = []
    buffer = None
    
    for chunk in chunks:
        if buffer is None:
            buffer = chunk
            continue
        
        buffer_size = len(buffer["chunk_text"])
        chunk_size = len(chunk["chunk_text"])
        
        # If buffer is too small, merge with current chunk
        if buffer_size < min_size:
            buffer["chunk_text"] = buffer["chunk_text"] + "\n\n" + chunk["chunk_text"]
            # Keep the section heading of the first chunk
            continue
        
        # Buffer is large enough, add it to merged
        merged.append(buffer)
        buffer = chunk
    
    # Add final buffer
    if buffer:
        merged.append(buffer)
    
    return merged


def chunk_document(text: str, headings: list[tuple[int, str]] = None) -> list[dict]:
    """
    Main chunking function with default settings.
    
    Returns:
        List of chunk dicts ready for storage
    """
    return split_into_chunks(text, headings=headings)
