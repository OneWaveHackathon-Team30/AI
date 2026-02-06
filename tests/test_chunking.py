import pytest
from src.ingest.chunk import split_into_chunks, chunk_document, _merge_small_chunks


def test_basic_chunking():
    """Test basic text splitting"""
    text = "\n\n".join([f"Paragraph {i}" * 50 for i in range(10)])
    chunks = chunk_document(text)
    
    assert len(chunks) > 0
    for chunk in chunks:
        assert "chunk_text" in chunk
        assert "chunk_index" in chunk
        assert "chunk_id" in chunk


def test_chunk_size_constraints():
    """Test that chunks respect min/max size"""
    text = "\n\n".join([f"Short paragraph {i}." for i in range(50)])
    chunks = split_into_chunks(text, min_size=300, max_size=600)
    
    for chunk in chunks:
        chunk_size = len(chunk["chunk_text"])
        # Should be at least min_size (or close to it for edge cases)
        assert chunk_size >= 200 or chunk == chunks[-1]  # Last chunk can be smaller
        # Should not exceed max_size significantly
        assert chunk_size <= 800  # Allow some overflow for boundary preservation


def test_heading_preservation():
    """Test that headings are tracked"""
    text = "Introduction\n\nSome intro text here.\n\nMethodology\n\nMore text about methods."
    headings = [(1, "Introduction"), (1, "Methodology")]
    
    chunks = chunk_document(text, headings=headings)
    
    # Should have headings in section_heading
    section_headings = [c.get("section_heading") for c in chunks]
    assert any(h in ["Introduction", "Methodology"] for h in section_headings if h)


def test_merge_small_chunks():
    """Test that small chunks get merged"""
    small_chunks = [
        {"chunk_text": "A" * 100, "section_heading": None},
        {"chunk_text": "B" * 100, "section_heading": None},
        {"chunk_text": "C" * 500, "section_heading": None},
    ]
    
    merged = _merge_small_chunks(small_chunks, min_size=300)
    
    # First two should be merged
    assert len(merged) < len(small_chunks)
    assert len(merged[0]["chunk_text"]) >= 200


def test_empty_text():
    """Test handling of empty text"""
    chunks = chunk_document("")
    assert len(chunks) == 0


def test_chunk_indices():
    """Test that chunk indices are sequential"""
    text = "\n\n".join([f"Paragraph {i}" * 50 for i in range(5)])
    chunks = chunk_document(text)
    
    indices = [c["chunk_index"] for c in chunks]
    assert indices == list(range(len(chunks)))
