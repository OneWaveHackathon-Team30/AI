from src.models.schemas import GenerateRequest, Citation
from src.rag.citations import format_citations


STAGE_A_PROMPT = """You are a technical evidence analyst. Your job is to summarize the provided technical blog excerpts into clear, factual bullet points.

Retrieved Technical Content:
{chunks_content}

Sources:
{citations}

Task: Create a concise evidence summary with the following sections:
1. **Reliability Practices** - What production systems do for reliability
2. **Observability Patterns** - How systems are monitored/debugged
3. **Architecture Patterns** - Common design patterns mentioned
4. **Technical Constraints** - Real-world limitations/tradeoffs discussed

Output Format (bullet points only, cite sources with [N]):
"""


STAGE_B_PROMPT = """You are an expert at designing practical software engineering take-home assignments.

User Request:
- Role: {role}
- Level: {level}
- Stack: {stack}
- Domain: {domain}
- Focus: {focus}
- Time Limit: {time_limit_hours} hours

Evidence Summary (from real tech blogs):
{evidence_summary}

Available Sources:
{citations}

Your Task: Generate a realistic take-home coding assignment that:
1. Reflects real-world problems (based on evidence above)
2. Is completable in {time_limit_hours} hours for a {level} engineer
3. Tests {focus} skills specifically
4. Uses the stack: {stack}

**Critical Requirements:**
- MUST include at least 3 citations in the output
- Context and constraints MUST be grounded in the evidence (cite sources with [N])
- Requirements must be testable (no vague terms like "appropriate" or "reasonable")
- Include at least 3 non-functional requirements (latency, error handling, retry, idempotency, logging, etc.)

Output ONLY valid JSON matching this exact schema:
{{
  "task_title": "...",
  "context": {{
    "problem_background": "...",
    "why_now": "..."
  }},
  "requirements": {{
    "must": ["..."],
    "should": ["..."],
    "could": ["..."]
  }},
  "constraints": {{
    "functional": ["..."],
    "non_functional": ["at least 3 items here"],
    "out_of_scope": ["..."]
  }},
  "api_spec": {{
    "endpoints": [
      {{"method":"GET","path":"/...","description":"..."}}
    ]
  }},
  "data_spec": {{
    "entities": [{{"name":"...","fields":[{{"name":"id","type":"uuid"}}]}}],
    "sample_data": [{{}}]
  }},
  "deliverables": ["README", "tests", "design.md"],
  "rubric": [
    {{"category":"correctness","weight":30,"what_to_check":["..."]}},
    {{"category":"code_quality","weight":20,"what_to_check":["..."]}},
    {{"category":"reliability","weight":30,"what_to_check":["..."]}},
    {{"category":"docs","weight":20,"what_to_check":["..."]}}
  ],
  "follow_up_questions": ["...", "...", "...", "...", "..."],
  "citations": [
    {{"company":"...","title":"...","url":"...","published_at":"YYYY-MM-DD","used_for":"context/constraints/etc"}}
  ]
}}
"""


STAGE_C_PROMPT = """You are a quality reviewer for coding assignments. Review the generated assignment and check for:

Generated Assignment:
{generated_json}

Validation Checklist:
- [ ] Has at least 3 citations?
- [ ] Context cites specific sources?
- [ ] Requirements are testable (no vague language)?
- [ ] At least 3 non-functional requirements?
- [ ] API spec is complete?
- [ ] Data spec includes sample data?
- [ ] Rubric adds to 100 weight?
- [ ] 5 follow-up questions?

If issues found: Output corrected JSON.
If valid: Output "VALID" and the same JSON.

Output only JSON or "VALID" + JSON:
"""


def build_stage_a_prompt(chunks: list[dict], citations: list[Citation]) -> str:
    """Build evidence summary prompt"""
    chunks_content = "\n\n---\n\n".join(
        [f"[Chunk {i+1}]\n{chunk['chunk_text'][:1000]}" for i, chunk in enumerate(chunks[:8])]
    )
    citations_text = format_citations(citations)
    
    return STAGE_A_PROMPT.format(
        chunks_content=chunks_content,
        citations=citations_text,
    )


def build_stage_b_prompt(
    request: GenerateRequest,
    evidence_summary: str,
    citations: list[Citation],
) -> str:
    """Build task generation prompt"""
    citations_text = format_citations(citations)
    
    return STAGE_B_PROMPT.format(
        role=request.role,
        level=request.level,
        stack=", ".join(request.stack),
        domain=request.domain,
        focus=", ".join(request.focus) if request.focus else "general engineering",
        time_limit_hours=request.time_limit_hours,
        evidence_summary=evidence_summary,
        citations=citations_text,
    )


def build_stage_c_prompt(generated_json: str) -> str:
    """Build validation/correction prompt"""
    return STAGE_C_PROMPT.format(generated_json=generated_json)
