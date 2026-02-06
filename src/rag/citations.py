from src.models.schemas import Citation


def format_citations(citations: list[Citation]) -> str:
    """
    Format citations for inclusion in prompts.
    
    Returns formatted string like:
    [1] AWS - Building Resilient Systems (2023-05-15)
        https://aws.amazon.com/blogs/...
        Used for: context, constraints
    """
    lines = []
    for idx, cite in enumerate(citations, 1):
        lines.append(f"[{idx}] {cite.company} - {cite.title}")
        if cite.published_at:
            lines.append(f"    Published: {cite.published_at}")
        lines.append(f"    URL: {cite.url}")
        lines.append(f"    Used for: {cite.used_for}")
        lines.append("")
    
    return "\n".join(lines)


def deduplicate_citations(citations: list[Citation]) -> list[Citation]:
    """Remove duplicate citations by URL"""
    seen = set()
    unique = []
    
    for cite in citations:
        if cite.url not in seen:
            seen.add(cite.url)
            unique.append(cite)
    
    return unique


def group_citations_by_company(citations: list[Citation]) -> dict[str, list[Citation]]:
    """Group citations by company for analysis"""
    groups = {}
    for cite in citations:
        if cite.company not in groups:
            groups[cite.company] = []
        groups[cite.company].append(cite)
    
    return groups
