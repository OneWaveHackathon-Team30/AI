import numpy as np
import faiss
import pickle
from pathlib import Path
from typing import Optional
from src.config import settings


class VectorIndex:
    def __init__(self, dimension: int = 384, index_path: Optional[Path] = None):
        """
        Initialize FAISS vector index.
        
        Args:
            dimension: Embedding vector dimension (default 384 for all-MiniLM-L6-v2)
            index_path: Path to save/load index
        """
        self.dimension = dimension
        self.index_path = index_path or settings.vector_index_path
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.index: Optional[faiss.Index] = None
        self.chunk_ids: list[str] = []
        
        if self._index_file_exists():
            self.load()
        else:
            self._initialize_index()

    def _initialize_index(self):
        """Create a new FAISS index (L2 distance)"""
        self.index = faiss.IndexFlatL2(self.dimension)
        self.chunk_ids = []

    def _index_file_exists(self) -> bool:
        """Check if saved index exists"""
        return (
            self.index_path.with_suffix(".faiss").exists() 
            and self.index_path.with_suffix(".pkl").exists()
        )

    def add_vectors(self, vectors: np.ndarray, chunk_ids: list[str]):
        """
        Add vectors to the index.
        
        Args:
            vectors: np.ndarray of shape (n, dimension)
            chunk_ids: List of chunk IDs corresponding to vectors
        """
        if self.index is None:
            self._initialize_index()
        
        if len(vectors) != len(chunk_ids):
            raise ValueError("Number of vectors must match number of chunk_ids")
        
        # Ensure float32
        vectors = vectors.astype(np.float32)
        
        # Normalize for cosine similarity (optional, but recommended)
        faiss.normalize_L2(vectors)
        
        self.index.add(vectors)
        self.chunk_ids.extend(chunk_ids)

    def search(self, query_vector: np.ndarray, k: int = 8) -> tuple[list[str], list[float]]:
        """
        Search for top-k similar vectors.
        
        Args:
            query_vector: Query embedding of shape (1, dimension) or (dimension,)
            k: Number of results to return
            
        Returns:
            (chunk_ids, distances): Lists of chunk IDs and their distances
        """
        if self.index is None or self.index.ntotal == 0:
            return [], []
        
        # Reshape if needed
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        
        # Ensure float32 and normalize
        query_vector = query_vector.astype(np.float32)
        faiss.normalize_L2(query_vector)
        
        # Search
        k = min(k, self.index.ntotal)
        distances, indices = self.index.search(query_vector, k)
        
        # Map indices to chunk_ids
        result_chunk_ids = [self.chunk_ids[idx] for idx in indices[0]]
        result_distances = distances[0].tolist()
        
        return result_chunk_ids, result_distances

    def save(self):
        """Save index and metadata to disk"""
        if self.index is None:
            raise ValueError("No index to save")
        
        faiss_file = self.index_path.with_suffix(".faiss")
        metadata_file = self.index_path.with_suffix(".pkl")
        
        faiss.write_index(self.index, str(faiss_file))
        
        with open(metadata_file, "wb") as f:
            pickle.dump({"chunk_ids": self.chunk_ids, "dimension": self.dimension}, f)

    def load(self):
        """Load index and metadata from disk"""
        faiss_file = self.index_path.with_suffix(".faiss")
        metadata_file = self.index_path.with_suffix(".pkl")
        
        if not faiss_file.exists() or not metadata_file.exists():
            raise FileNotFoundError("Index files not found")
        
        self.index = faiss.read_index(str(faiss_file))
        
        with open(metadata_file, "rb") as f:
            metadata = pickle.load(f)
            self.chunk_ids = metadata["chunk_ids"]
            self.dimension = metadata["dimension"]

    def get_size(self) -> int:
        """Get number of vectors in index"""
        return self.index.ntotal if self.index else 0
