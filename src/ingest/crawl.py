import requests
import hashlib
from urllib.parse import urlparse
from datetime import datetime
from typing import Optional
from bs4 import BeautifulSoup
from src.config import settings


def is_whitelisted(url: str) -> bool:
    """Check if URL domain is in whitelist"""
    domain = urlparse(url).netloc
    # Remove 'www.' prefix if present
    domain = domain.replace("www.", "")
    return any(domain.endswith(allowed) or allowed in domain for allowed in settings.whitelist_domains)


def infer_company(domain: str) -> str:
    """Infer company name from domain"""
    domain_map = {
        "aws.amazon.com": "AWS",
        "cloudflare.com": "Cloudflare",
        "netflixtechblog.com": "Netflix",
        "eng.uber.com": "Uber",
        "stripe.com": "Stripe",
        "d2.naver.com": "Naver",
        "tech.kakao.com": "Kakao",
        "engineering.linecorp.com": "LINE",
    }
    
    for key, company in domain_map.items():
        if key in domain:
            return company
    
    return "unknown"


def fetch_url(url: str, timeout: int = 30) -> tuple[str, int]:
    """
    Fetch URL content.
    
    Returns:
        (html_content, status_code)
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.text, response.status_code
    except requests.RequestException as e:
        raise RuntimeError(f"Failed to fetch {url}: {e}")


def extract_metadata(html: str, url: str) -> dict:
    """
    Extract metadata from HTML.
    
    Returns:
        {
            "title": str,
            "published_at": datetime | None,
            "tags": list[str]
        }
    """
    soup = BeautifulSoup(html, "html.parser")
    
    # Extract title
    title = "Untitled"
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    elif soup.find("h1"):
        title = soup.find("h1").get_text().strip()
    
    # Extract published date (try multiple meta tags)
    published_at = None
    date_selectors = [
        ("meta", {"property": "article:published_time"}),
        ("meta", {"name": "publish-date"}),
        ("meta", {"name": "date"}),
        ("time", {"datetime": True}),
    ]
    
    for tag, attrs in date_selectors:
        elem = soup.find(tag, attrs)
        if elem:
            date_str = elem.get("content") or elem.get("datetime")
            if date_str:
                try:
                    published_at = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    break
                except (ValueError, AttributeError):
                    pass
    
    # Extract tags
    tags = []
    tag_selectors = [
        ("meta", {"name": "keywords"}),
        ("meta", {"property": "article:tag"}),
    ]
    
    for tag, attrs in tag_selectors:
        elems = soup.find_all(tag, attrs)
        for elem in elems:
            content = elem.get("content", "")
            if content:
                tags.extend([t.strip() for t in content.split(",") if t.strip()])
    
    return {
        "title": title[:500],  # Limit title length
        "published_at": published_at,
        "tags": list(set(tags))[:20],  # Dedupe and limit
    }


def calculate_content_hash(content: str) -> str:
    """Calculate SHA256 hash of content for deduplication"""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def crawl_url(url: str) -> dict:
    """
    Main crawl function: fetch URL and extract all metadata.
    
    Returns:
        {
            "url": str,
            "domain": str,
            "company": str,
            "html": str,
            "title": str,
            "published_at": datetime | None,
            "tags": list[str],
            "fetched_at": datetime,
            "content_hash": str
        }
    """
    if not is_whitelisted(url):
        raise ValueError(f"URL {url} is not in whitelist")
    
    html, _ = fetch_url(url)
    
    parsed = urlparse(url)
    domain = parsed.netloc.replace("www.", "")
    company = infer_company(domain)
    
    metadata = extract_metadata(html, url)
    content_hash = calculate_content_hash(html)
    
    return {
        "url": url,
        "domain": domain,
        "company": company,
        "html": html,
        "title": metadata["title"],
        "published_at": metadata["published_at"],
        "tags": metadata["tags"],
        "fetched_at": datetime.now(),
        "content_hash": content_hash,
    }
