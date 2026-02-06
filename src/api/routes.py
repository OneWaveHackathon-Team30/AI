from fastapi import APIRouter, HTTPException
from src.models.schemas import GenerateRequest, GenerateResponse
from src.rag.generate import TaskGenerator
from src.storage.meta_db import MetaDB

router = APIRouter()
generator = TaskGenerator()


@router.post("/generate", response_model=GenerateResponse)
async def generate_task(request: GenerateRequest):
    """
    Generate a practical development task based on RAG retrieval.
    
    This endpoint:
    1. Retrieves relevant chunks from vector DB
    2. Builds context with citations
    3. Generates structured task using LLM
    4. Validates output schema
    """
    try:
        # Don't use stack_filter to get more diverse citations
        response = generator.generate(request)
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@router.get("/stats")
async def get_stats():
    """Get system statistics"""
    try:
        meta_db = MetaDB()
        stats = meta_db.get_stats()
        return {
            "status": "ok",
            "documents": stats["document_count"],
            "chunks": stats["chunk_count"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/demo", response_model=GenerateResponse)
async def generate_task_demo(request: GenerateRequest):
    """
    Demo endpoint with sample response for MVP presentations.
    Returns a pre-generated task example based on real tech blog insights.
    """
    return GenerateResponse(
        task_title="Build a Resilient Rate-Limited API Service",
        context={
            "problem_background": "Modern web services must handle traffic spikes while protecting backend resources. Companies like Stripe process millions of API requests per second and use sophisticated rate limiting to ensure service reliability.",
            "why_now": "Understanding rate limiting and API reliability patterns is essential for backend engineers working on production systems."
        },
        requirements={
            "must": [
                "Implement a REST API with at least 3 endpoints (GET /users, POST /users, GET /health)",
                "Add rate limiting per API key (100 requests per minute)",
                "Return proper HTTP 429 status when rate limit exceeded",
                "Include retry-after header in 429 responses"
            ],
            "should": [
                "Add logging for rate limit violations",
                "Implement exponential backoff in client example",
                "Support multiple rate limit tiers (free: 100/min, premium: 1000/min)"
            ],
            "could": [
                "Add distributed rate limiting with Redis",
                "Implement token bucket algorithm",
                "Add metrics endpoint for monitoring"
            ]
        },
        constraints={
            "functional": [
                "Rate limits must be accurate within 5% margin",
                "API must return responses within 200ms under normal load",
                "Health endpoint must always be accessible"
            ],
            "non_functional": [
                "Handle 100 concurrent requests without errors",
                "Log all rate limit violations with timestamp and API key",
                "Include unit tests with >80% coverage",
                "Document all endpoints with request/response examples"
            ],
            "out_of_scope": [
                "Authentication/authorization implementation",
                "Database persistence (in-memory is fine)",
                "Frontend UI",
                "Deployment configuration"
            ]
        },
        api_spec={
            "endpoints": [
                {
                    "method": "GET",
                    "path": "/users",
                    "description": "List all users",
                    "request": None,
                    "response": {"users": [{"id": "123", "name": "Alice"}]}
                },
                {
                    "method": "POST",
                    "path": "/users",
                    "description": "Create a new user",
                    "request": {"name": "Bob"},
                    "response": {"id": "456", "name": "Bob"}
                },
                {
                    "method": "GET",
                    "path": "/health",
                    "description": "Health check",
                    "request": None,
                    "response": {"status": "healthy"}
                }
            ]
        },
        data_spec={
            "entities": [
                {
                    "name": "User",
                    "fields": [
                        {"name": "id", "type": "string", "description": "Unique identifier"},
                        {"name": "name", "type": "string", "description": "User display name"}
                    ]
                },
                {
                    "name": "RateLimit",
                    "fields": [
                        {"name": "api_key", "type": "string", "description": "Client API key"},
                        {"name": "requests", "type": "integer", "description": "Request count"},
                        {"name": "window_start", "type": "timestamp", "description": "Rate limit window start"}
                    ]
                }
            ],
            "sample_data": [
                {"id": "1", "name": "Alice"},
                {"id": "2", "name": "Bob"},
                {"id": "3", "name": "Charlie"}
            ]
        },
        deliverables=[
            "README.md with setup and usage instructions",
            "Source code in Python with FastAPI",
            "Unit tests with pytest",
            "Example client script demonstrating rate limiting"
        ],
        rubric=[
            {"category": "Functionality", "weight": 30, "what_to_check": ["Rate limiting works correctly", "Proper HTTP status codes"]},
            {"category": "Code Quality", "weight": 20, "what_to_check": ["Clean code structure", "Proper error handling"]},
            {"category": "Testing", "weight": 20, "what_to_check": ["Unit tests pass", "Test coverage >80%"]},
            {"category": "Documentation", "weight": 15, "what_to_check": ["Clear README", "API examples provided"]},
            {"category": "Performance", "weight": 15, "what_to_check": ["Handles 100 concurrent requests", "Response time <200ms"]}
        ],
        follow_up_questions=[
            "How would you implement distributed rate limiting across multiple servers?",
            "What are the trade-offs between token bucket and sliding window algorithms?",
            "How would you handle rate limit synchronization in a microservices architecture?"
        ],
        citations=[
            {
                "company": "Stripe",
                "title": "Scaling your API with rate limiters",
                "url": "https://stripe.com/blog/rate-limiters",
                "published_at": "2017-11-15",
                "used_for": "context"
            },
            {
                "company": "AWS",
                "title": "Exponential Backoff And Jitter",
                "url": "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/",
                "published_at": "2015-03-04",
                "used_for": "requirements"
            },
            {
                "company": "Stripe",
                "title": "Idempotency Keys",
                "url": "https://stripe.com/blog/idempotency",
                "published_at": "2016-09-20",
                "used_for": "constraints"
            }
        ]
    )

