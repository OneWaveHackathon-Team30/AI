import pytest
import numpy as np
from src.storage.vector_index import VectorIndex
from src.storage.meta_db import MetaDB
from src.rag.retrieve import Retriever
from sentence_transformers import SentenceTransformer
import tempfile
from pathlib import Path


@pytest.fixture
def temp_db():
    """Create temporary database for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        yield MetaDB(db_path)


@pytest.fixture
def temp_index():
    """Create temporary vector index for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        index_path = Path(tmpdir) / "test_index"
        yield VectorIndex(dimension=384, index_path=index_path)


@pytest.fixture
def mock_retriever(temp_db, temp_index):
    """Create retriever with mock data"""
    # Add mock document
    temp_db.insert_document(
        doc_id="doc1",
        company="TestCo",
        domain="test.com",
        url="https://test.com/article",
        title="Test Article",
        content_hash="hash123",
        fetched_at=__import__("datetime").datetime.now(),
    )
    
    # Add mock chunks
    temp_db.insert_chunk(
        chunk_id="chunk1",
        doc_id="doc1",
        chunk_text="This is about Python backend development and FastAPI",
        chunk_index=0,
    )
    
    temp_db.insert_chunk(
        chunk_id="chunk2",
        doc_id="doc1",
        chunk_text="Observability and monitoring are critical for production systems",
        chunk_index=1,
    )
    
    # Create embeddings
    model = SentenceTransformer("all-MiniLM-L6-v2")
    texts = [
        "This is about Python backend development and FastAPI",
        "Observability and monitoring are critical for production systems",
    ]
    embeddings = model.encode(texts)
    temp_index.add_vectors(np.array(embeddings), ["chunk1", "chunk2"])
    
    retriever = Retriever(meta_db=temp_db, vector_index=temp_index, embed_model=model)
    return retriever


def test_vector_search_basic(mock_retriever):
    """Test basic vector search"""
    results = mock_retriever.retrieve("Python FastAPI backend", top_k=2)
    
    assert len(results) > 0
    assert "chunk_text" in results[0]
    assert "distance" in results[0]


def test_top_k_parameter(mock_retriever):
    """Test that top_k limits results"""
    results = mock_retriever.retrieve("Python", top_k=1)
    assert len(results) <= 1


def test_keyword_filtering(mock_retriever):
    """Test stack keyword filtering"""
    results = mock_retriever.retrieve("backend", top_k=10, stack_filter=["Python"])
    
    # Should return only chunks mentioning Python
    for result in results:
        assert "Python" in result["chunk_text"] or "python" in result["chunk_text"].lower()


def test_citations_building(mock_retriever):
    """Test citation building from chunks"""
    results = mock_retriever.retrieve("Python backend", top_k=2)
    citations = mock_retriever.build_citations(results)
    
    assert len(citations) > 0
    assert hasattr(citations[0], "company")
    assert hasattr(citations[0], "title")
    assert hasattr(citations[0], "url")


def test_retrieve_with_citations(mock_retriever):
    """Test combined retrieve + citations"""
    chunks, citations = mock_retriever.retrieve_with_citations("Python backend")
    
    assert len(chunks) > 0
    assert len(citations) > 0
    assert len(citations) <= len(chunks)  # Deduplicated by URL
