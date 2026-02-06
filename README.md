# RAG Task Generator

A RAG-based system that generates practical, real-world software engineering take-home assignments by analyzing technical blog posts from top tech companies.

## Features

- 📚 **Document Ingestion**: Crawl and process tech blogs from whitelisted domains (AWS, Netflix, Uber, Stripe, etc.)
- 🔍 **Vector Search**: FAISS-based semantic search for relevant technical content
- 🤖 **LLM Generation**: Generate structured coding assignments with proper citations
- ✅ **Schema Validation**: Pydantic-based validation ensuring quality outputs
- 🎯 **Customizable**: Filter by role, level, stack, domain, and focus areas

## Architecture

```
src/
├── api/          # FastAPI server
├── ingest/       # Document crawling, extraction, chunking
├── rag/          # Retrieval, prompts, LLM generation
├── storage/      # SQLite (metadata) + FAISS (vectors)
└── models/       # Pydantic schemas
```

## Installation

### Prerequisites
- Python 3.11+
- pip or uv

### Setup

```bash
# Clone repository
cd rag-task-generator

# Install dependencies
pip install -e .

# Or with uv (faster)
uv pip install -e .

# Create .env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

## Environment Variables

Create a `.env` file:

```env
# LLM Provider (gemini, openai, or local)
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=gemini-2.5-flash

# Alternative: OpenAI
# LLM_PROVIDER=openai
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4

# Embedding Provider
EMBEDDING_PROVIDER=sentence_transformers
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Paths
DATA_DIR=./data

# RAG Settings
TOP_K=8
CHUNK_MIN_SIZE=300
CHUNK_MAX_SIZE=600
```

**Get Gemini API Key:** https://aistudio.google.com/app/apikey

## Usage

### 1. Ingest Documents

First, create a `seeds.txt` file with URLs to crawl (one per line):

```txt
https://aws.amazon.com/blogs/architecture/...
https://netflixtechblog.com/...
https://eng.uber.com/...
```

Then run the ingest pipeline:

```bash
python -m src.ingest --seed_urls seeds.txt
```

This will:
1. Crawl each URL
2. Extract main content
3. Chunk into 300-600 char segments
4. Generate embeddings
5. Store in SQLite + FAISS

### 2. Start API Server

```bash
python -m src.api.main
```

Server runs at http://localhost:8000

### 3. Generate Tasks

**Check system status:**
```bash
curl http://localhost:8000/stats
```

**Generate a task:**
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "role": "backend",
    "level": "junior",
    "stack": ["python", "fastapi", "postgres"],
    "domain": "payments",
    "focus": ["reliability", "observability"],
    "time_limit_hours": 6
  }'
```

**Response structure:**
```json
{
  "task_title": "Build a Resilient Payment Processing Service",
  "context": {
    "problem_background": "...",
    "why_now": "..."
  },
  "requirements": {
    "must": ["..."],
    "should": ["..."],
    "could": ["..."]
  },
  "constraints": {
    "functional": ["..."],
    "non_functional": ["Handle 100 req/s", "99% uptime", "Log all errors"],
    "out_of_scope": ["..."]
  },
  "api_spec": {
    "endpoints": [...]
  },
  "data_spec": {
    "entities": [...],
    "sample_data": [...]
  },
  "deliverables": ["README", "tests", "design.md"],
  "rubric": [...],
  "follow_up_questions": [...],
  "citations": [
    {
      "company": "Stripe",
      "title": "Building Reliable Payment Systems",
      "url": "https://stripe.com/blog/...",
      "published_at": "2023-05-15",
      "used_for": "context"
    }
  ]
}
```

## Development

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_chunking.py -v
```

### Whitelist Domains

Configured in `src/config.py`:
- aws.amazon.com
- cloudflare.com
- netflixtechblog.com
- eng.uber.com
- stripe.com
- d2.naver.com
- tech.kakao.com
- engineering.linecorp.com

## Quality Rules

The system enforces these quality constraints:

1. **Minimum 3 Citations**: Every generated task includes at least 3 source citations
2. **Testable Requirements**: No vague terms like "appropriate" or "reasonable"
3. **Non-Functional Requirements**: At least 3 (latency, error handling, logging, etc.)
4. **Evidence-Based**: Context and constraints cite specific technical blog posts

## Project Structure

```
.
├── src/
│   ├── api/
│   │   ├── main.py           # FastAPI app
│   │   └── routes.py         # API endpoints
│   ├── ingest/
│   │   ├── crawl.py          # URL fetching
│   │   ├── extract.py        # Content extraction
│   │   ├── chunk.py          # Text chunking
│   │   └── __main__.py       # CLI entrypoint
│   ├── rag/
│   │   ├── retrieve.py       # Vector search
│   │   ├── prompt.py         # LLM prompts
│   │   ├── generate.py       # Task generation
│   │   └── citations.py      # Citation builder
│   ├── storage/
│   │   ├── meta_db.py        # SQLite metadata
│   │   └── vector_index.py   # FAISS vector index
│   ├── models/
│   │   └── schemas.py        # Pydantic models
│   └── config.py             # Settings
├── tests/                    # Pytest tests
├── data/                     # SQLite + FAISS files
├── pyproject.toml
├── phase.md                  # Implementation plan
└── README.md
```

## Troubleshooting

**No documents found:**
- Run ingest first: `python -m src.ingest --seed_urls seeds.txt`
- Check that URLs are from whitelisted domains

**Insufficient citations error:**
- Need at least 3 diverse documents ingested
- Add more seed URLs and re-run ingest

**Gemini API errors:**
- Verify `GEMINI_API_KEY` in `.env`
- Get key from https://aistudio.google.com/app/apikey
- Check API quota/rate limits

**OpenAI API errors (if using OpenAI):**
- Set `LLM_PROVIDER=openai` in `.env`
- Verify `OPENAI_API_KEY` in `.env`
- Check API quota/rate limits

## Roadmap

- [ ] Hybrid search (BM25 + vector)
- [ ] Reranking with cross-encoder
- [ ] Admin UI for whitelist management
- [ ] Support for local LLMs (Llama, Mistral)
- [ ] PostgreSQL + pgvector backend

## License

MIT
