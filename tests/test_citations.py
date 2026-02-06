import pytest
from src.rag.citations import (
    format_citations,
    deduplicate_citations,
    group_citations_by_company,
)
from src.models.schemas import Citation


@pytest.fixture
def sample_citations():
    return [
        Citation(
            company="AWS",
            title="Building Resilient Systems",
            url="https://aws.amazon.com/blog/1",
            published_at="2023-05-15",
            used_for="context",
        ),
        Citation(
            company="Netflix",
            title="Observability at Scale",
            url="https://netflixtechblog.com/obs",
            published_at="2023-06-01",
            used_for="constraints",
        ),
        Citation(
            company="AWS",
            title="Serverless Patterns",
            url="https://aws.amazon.com/blog/2",
            published_at="2023-07-10",
            used_for="architecture",
        ),
    ]


def test_format_citations(sample_citations):
    """Test citation formatting"""
    formatted = format_citations(sample_citations)
    
    assert "[1] AWS" in formatted
    assert "[2] Netflix" in formatted
    assert "Building Resilient Systems" in formatted
    assert "https://aws.amazon.com/blog/1" in formatted
    assert "Used for: context" in formatted


def test_deduplicate_citations():
    """Test citation deduplication by URL"""
    citations = [
        Citation(company="A", title="T1", url="http://a.com/1", used_for="test"),
        Citation(company="A", title="T1", url="http://a.com/1", used_for="test"),
        Citation(company="B", title="T2", url="http://b.com/2", used_for="test"),
    ]
    
    unique = deduplicate_citations(citations)
    assert len(unique) == 2
    
    urls = [c.url for c in unique]
    assert "http://a.com/1" in urls
    assert "http://b.com/2" in urls


def test_group_by_company(sample_citations):
    """Test grouping citations by company"""
    groups = group_citations_by_company(sample_citations)
    
    assert "AWS" in groups
    assert "Netflix" in groups
    assert len(groups["AWS"]) == 2
    assert len(groups["Netflix"]) == 1


def test_citation_metadata():
    """Test that Citation model validates correctly"""
    citation = Citation(
        company="TestCo",
        title="Test Article",
        url="https://test.com/article",
        published_at="2023-01-01",
        used_for="context",
    )
    
    assert citation.company == "TestCo"
    assert citation.title == "Test Article"
    assert citation.url == "https://test.com/article"


def test_citation_optional_date():
    """Test that published_at is optional"""
    citation = Citation(
        company="TestCo",
        title="Test Article",
        url="https://test.com/article",
        used_for="context",
    )
    
    assert citation.published_at is None
