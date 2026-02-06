import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional
from src.config import settings


class MetaDB:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or settings.meta_db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    company TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    published_at TEXT,
                    tags TEXT,
                    fetched_at TEXT NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    chunk_text TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    section_heading TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_documents_hash ON documents(content_hash)")
            conn.commit()

    def insert_document(
        self,
        doc_id: str,
        company: str,
        domain: str,
        url: str,
        title: str,
        content_hash: str,
        fetched_at: datetime,
        published_at: Optional[datetime] = None,
        tags: Optional[list[str]] = None,
    ) -> bool:
        """Insert a new document. Returns True if inserted, False if duplicate."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO documents (doc_id, company, domain, url, title, 
                                         published_at, tags, fetched_at, content_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc_id,
                        company,
                        domain,
                        url,
                        title,
                        published_at.isoformat() if published_at else None,
                        ",".join(tags) if tags else "",
                        fetched_at.isoformat(),
                        content_hash,
                    ),
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def document_exists(self, content_hash: str) -> bool:
        """Check if document with this hash already exists"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT 1 FROM documents WHERE content_hash = ? LIMIT 1",
                (content_hash,)
            )
            return cursor.fetchone() is not None

    def get_document(self, doc_id: str) -> Optional[dict]:
        """Get document by ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM documents WHERE doc_id = ?",
                (doc_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def insert_chunk(
        self,
        chunk_id: str,
        doc_id: str,
        chunk_text: str,
        chunk_index: int,
        section_heading: Optional[str] = None,
    ) -> bool:
        """Insert a chunk"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO chunks (chunk_id, doc_id, chunk_text, chunk_index, section_heading)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (chunk_id, doc_id, chunk_text, chunk_index, section_heading),
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def get_chunk(self, chunk_id: str) -> Optional[dict]:
        """Get chunk by ID with document metadata"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT c.*, d.company, d.domain, d.url, d.title, d.published_at
                FROM chunks c
                JOIN documents d ON c.doc_id = d.doc_id
                WHERE c.chunk_id = ?
                """,
                (chunk_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_chunks_by_doc(self, doc_id: str) -> list[dict]:
        """Get all chunks for a document"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM chunks WHERE doc_id = ? ORDER BY chunk_index",
                (doc_id,)
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> dict:
        """Get database statistics"""
        with sqlite3.connect(self.db_path) as conn:
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            return {
                "document_count": doc_count,
                "chunk_count": chunk_count,
            }
