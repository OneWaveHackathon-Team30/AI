import trafilatura
from bs4 import BeautifulSoup
from typing import Optional


def extract_main_content(html: str) -> str:
    """
    Extract main article content from HTML using trafilatura.
    
    Args:
        html: Raw HTML string
        
    Returns:
        Clean text content
    """
    # Try trafilatura first (best for articles)
    content = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        include_images=False,
        output_format="txt",
    )
    
    if content and len(content.strip()) > 100:
        return content.strip()
    
    # Fallback to BeautifulSoup if trafilatura fails
    return _extract_with_bs4(html)


def _extract_with_bs4(html: str) -> str:
    """Fallback extraction using BeautifulSoup"""
    soup = BeautifulSoup(html, "html.parser")
    
    # Remove script and style elements
    for script in soup(["script", "style", "nav", "footer", "header"]):
        script.decompose()
    
    # Try to find main content area
    main_content = (
        soup.find("article")
        or soup.find("main")
        or soup.find("div", class_=lambda x: x and ("content" in x or "article" in x))
        or soup.find("body")
    )
    
    if main_content:
        text = main_content.get_text(separator="\n", strip=True)
        return text
    
    return soup.get_text(separator="\n", strip=True)


def extract_headings(html: str) -> list[tuple[int, str]]:
    """
    Extract heading hierarchy from HTML.
    
    Returns:
        List of (level, text) tuples, e.g., [(1, "Introduction"), (2, "Setup")]
    """
    soup = BeautifulSoup(html, "html.parser")
    headings = []
    
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        level = int(tag.name[1])
        text = tag.get_text(strip=True)
        if text:
            headings.append((level, text))
    
    return headings


def clean_text(text: str) -> str:
    """
    Clean extracted text:
    - Remove excessive whitespace
    - Normalize line breaks
    - Remove special characters
    """
    # Normalize whitespace
    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]  # Remove empty lines
    
    # Join with single newline
    cleaned = "\n\n".join(lines)
    
    # Remove excessive newlines (more than 2 consecutive)
    while "\n\n\n" in cleaned:
        cleaned = cleaned.replace("\n\n\n", "\n\n")
    
    return cleaned.strip()
