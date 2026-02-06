import pytest
from pydantic import ValidationError
from src.models.schemas import (
    GenerateRequest,
    GenerateResponse,
    Citation,
    Context,
    Requirements,
    Constraints,
)


def test_generate_request_valid():
    """Test valid GenerateRequest"""
    request = GenerateRequest(
        role="backend",
        level="junior",
        stack=["python", "fastapi"],
        domain="payments",
        focus=["reliability"],
        time_limit_hours=6,
    )
    
    assert request.role == "backend"
    assert request.level == "junior"
    assert len(request.stack) == 2


def test_generate_request_defaults():
    """Test default values"""
    request = GenerateRequest(
        role="frontend",
        stack=["react"],
        domain="ecommerce",
    )
    
    assert request.level == "junior"
    assert request.focus == []
    assert request.time_limit_hours == 6


def test_generate_request_validation():
    """Test request validation"""
    with pytest.raises(ValidationError):
        GenerateRequest(
            role="backend",
            stack=["python"],
            domain="test",
            time_limit_hours=0,  # Invalid: must be >= 1
        )


def test_citation_minimum_requirement():
    """Test that citations field requires minimum 3 items"""
    # Valid: 3 citations
    valid_response = {
        "task_title": "Test Task",
        "context": {"problem_background": "test", "why_now": "test"},
        "requirements": {"must": ["a"], "should": [], "could": []},
        "constraints": {"functional": [], "non_functional": ["a", "b", "c"], "out_of_scope": []},
        "api_spec": {"endpoints": []},
        "data_spec": {"entities": [], "sample_data": []},
        "deliverables": ["README"],
        "rubric": [
            {"category": "correctness", "weight": 100, "what_to_check": ["test"]}
        ],
        "follow_up_questions": ["q1", "q2", "q3", "q4", "q5"],
        "citations": [
            {"company": "A", "title": "T1", "url": "http://a.com", "used_for": "test"},
            {"company": "B", "title": "T2", "url": "http://b.com", "used_for": "test"},
            {"company": "C", "title": "T3", "url": "http://c.com", "used_for": "test"},
        ],
    }
    
    response = GenerateResponse(**valid_response)
    assert len(response.citations) >= 3


def test_citation_too_few():
    """Test that < 3 citations raises error"""
    invalid_response = {
        "task_title": "Test Task",
        "context": {"problem_background": "test", "why_now": "test"},
        "requirements": {"must": ["a"], "should": [], "could": []},
        "constraints": {"functional": [], "non_functional": ["a", "b", "c"], "out_of_scope": []},
        "api_spec": {"endpoints": []},
        "data_spec": {"entities": [], "sample_data": []},
        "deliverables": ["README"],
        "rubric": [
            {"category": "correctness", "weight": 100, "what_to_check": ["test"]}
        ],
        "follow_up_questions": ["q1", "q2", "q3", "q4", "q5"],
        "citations": [
            {"company": "A", "title": "T1", "url": "http://a.com", "used_for": "test"},
        ],
    }
    
    with pytest.raises(ValidationError) as exc_info:
        GenerateResponse(**invalid_response)
    
    assert "at least 3" in str(exc_info.value).lower()


def test_response_structure_complete():
    """Test that response has all required fields"""
    response_data = {
        "task_title": "Build a Payment API",
        "context": {
            "problem_background": "Payments are critical",
            "why_now": "Scale is increasing",
        },
        "requirements": {
            "must": ["Implement API", "Write tests"],
            "should": ["Add logging"],
            "could": ["Add metrics"],
        },
        "constraints": {
            "functional": ["Use Python"],
            "non_functional": ["Handle errors", "Log events", "Retry on failure"],
            "out_of_scope": ["UI"],
        },
        "api_spec": {
            "endpoints": [
                {"method": "POST", "path": "/payment", "description": "Create payment"}
            ]
        },
        "data_spec": {
            "entities": [
                {
                    "name": "Payment",
                    "fields": [{"name": "id", "type": "uuid"}],
                }
            ],
            "sample_data": [{"id": "123"}],
        },
        "deliverables": ["README", "tests"],
        "rubric": [
            {"category": "correctness", "weight": 30, "what_to_check": ["Tests pass"]},
            {"category": "code_quality", "weight": 20, "what_to_check": ["Clean"]},
            {"category": "reliability", "weight": 30, "what_to_check": ["Errors handled"]},
            {"category": "docs", "weight": 20, "what_to_check": ["Complete"]},
        ],
        "follow_up_questions": ["Q1?", "Q2?", "Q3?", "Q4?", "Q5?"],
        "citations": [
            {"company": "A", "title": "T1", "url": "http://a.com", "used_for": "context"},
            {"company": "B", "title": "T2", "url": "http://b.com", "used_for": "constraints"},
            {"company": "C", "title": "T3", "url": "http://c.com", "used_for": "context"},
        ],
    }
    
    response = GenerateResponse(**response_data)
    
    assert response.task_title == "Build a Payment API"
    assert len(response.requirements.must) == 2
    assert len(response.constraints.non_functional) >= 3
    assert len(response.citations) >= 3
    assert sum(r.weight for r in response.rubric) == 100
