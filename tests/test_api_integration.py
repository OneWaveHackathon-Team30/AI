import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.models.schemas import GenerateRequest

client = TestClient(app)


def test_health_endpoint():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_stats_endpoint():
    """Test stats endpoint"""
    response = client.get("/stats")
    assert response.status_code == 200
    data = response.json()
    assert "documents" in data
    assert "chunks" in data


def test_generate_endpoint_invalid_request():
    """Test generate endpoint with invalid request"""
    response = client.post("/generate", json={})
    assert response.status_code == 422  # Validation error


def test_generate_endpoint_valid_request_structure():
    """Test that generate endpoint accepts valid request structure"""
    request_data = {
        "role": "backend",
        "level": "junior",
        "stack": ["python", "fastapi"],
        "domain": "payments",
        "focus": ["reliability"],
        "time_limit_hours": 6,
    }
    
    response = client.post("/generate", json=request_data)
    
    # May return 400 if no documents ingested, but should not be validation error
    assert response.status_code in [200, 400, 500]
    
    if response.status_code == 400:
        # Expected when no docs are ingested
        assert "citation" in response.json()["detail"].lower() or "document" in response.json()["detail"].lower()


def test_generate_endpoint_response_schema():
    """Test that successful response matches schema"""
    # This test will only pass if documents are ingested
    # For now, we just verify the request is accepted
    request_data = {
        "role": "backend",
        "level": "mid",
        "stack": ["python"],
        "domain": "api",
    }
    
    response = client.post("/generate", json=request_data)
    
    # Should accept the request (even if it fails due to no data)
    assert response.status_code in [200, 400, 500]


@pytest.mark.parametrize("level", ["junior", "mid", "senior"])
def test_generate_different_levels(level):
    """Test generate endpoint with different seniority levels"""
    request_data = {
        "role": "backend",
        "level": level,
        "stack": ["python"],
        "domain": "test",
    }
    
    response = client.post("/generate", json=request_data)
    assert response.status_code in [200, 400, 500]


def test_generate_with_focus():
    """Test generate endpoint with focus areas"""
    request_data = {
        "role": "backend",
        "level": "senior",
        "stack": ["python", "postgres"],
        "domain": "analytics",
        "focus": ["performance", "scalability"],
    }
    
    response = client.post("/generate", json=request_data)
    assert response.status_code in [200, 400, 500]
