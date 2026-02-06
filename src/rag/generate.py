import json
import openai
from typing import Optional
from src.config import settings
from src.models.schemas import GenerateRequest, GenerateResponse
from src.rag.retrieve import Retriever
from src.rag.prompt import build_stage_a_prompt, build_stage_b_prompt

try:
    import google.generativeai as genai
except ImportError:
    genai = None


class TaskGenerator:
    def __init__(self, retriever: Optional[Retriever] = None):
        self.retriever = retriever or Retriever()
        
        self.provider = settings.llm_provider
        
        if self.provider == "gemini":
            if not settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY not set in .env")
            if genai is None:
                raise ValueError("google-generativeai not installed. Run: pip install google-generativeai")
            genai.configure(api_key=settings.gemini_api_key)
            self.model = settings.gemini_model
            self.gemini_model = genai.GenerativeModel(self.model)
        elif self.provider == "openai":
            if not settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY not set")
            openai.api_key = settings.openai_api_key
            self.model = settings.openai_model
        else:
            self.model = "stub"

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        """
        Main generation pipeline:
        1. Retrieve relevant chunks
        2. Stage A: Summarize evidence
        3. Stage B: Generate task
        4. Validate schema
        """
        # Build query from request
        query = self._build_query(request)
        
        # Retrieve relevant chunks (without stack filter to get more diverse sources)
        chunks, citations = self.retriever.retrieve_with_citations(
            query=query,
            top_k=8,
            stack_filter=None,  # Don't filter to get diverse citations
        )
        
        # MVP: Relaxed citation requirement for demo
        if len(citations) < 2:
            raise ValueError(
                f"Insufficient citations found ({len(citations)}). Need at least 2. "
                "Try ingesting more documents first."
            )
        
        # Stage A: Evidence summary
        evidence_summary = self._stage_a_summarize(chunks, citations)
        
        # Stage B: Generate task
        task_json = self._stage_b_generate(request, evidence_summary, citations)
        
        # Parse and validate
        response = GenerateResponse.model_validate_json(task_json)
        
        return response

    def _build_query(self, request: GenerateRequest) -> str:
        """Build search query from request"""
        parts = [
            f"{request.role} engineering",
            request.domain,
        ]
        if request.focus:
            parts.extend(request.focus)
        parts.extend(request.stack)
        
        return " ".join(parts)

    def _stage_a_summarize(self, chunks: list[dict], citations: list) -> str:
        """Stage A: Summarize evidence from chunks"""
        prompt = build_stage_a_prompt(chunks, citations)
        
        if self.provider == "gemini":
            response = self.gemini_model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=1000,
                )
            )
            return response.text.strip()
        elif self.provider == "openai":
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a technical evidence analyst."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=1000,
            )
            return response.choices[0].message.content.strip()
        else:
            # Stub for local model
            return "Evidence summary: [Stubbed - Local model not implemented]"

    def _stage_b_generate(
        self,
        request: GenerateRequest,
        evidence_summary: str,
        citations: list,
    ) -> str:
        """Stage B: Generate task JSON"""
        prompt = build_stage_b_prompt(request, evidence_summary, citations)
        
        if self.provider == "gemini":
            # Retry logic for robust JSON generation
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = self.gemini_model.generate_content(
                        prompt,
                        generation_config=genai.types.GenerationConfig(
                            temperature=0.5,  # Lower temperature for more consistent output
                            max_output_tokens=8000,  # Increased for complete response
                            response_mime_type="application/json",
                        )
                    )
                    content = response.text.strip()
                    
                    # Extract JSON if wrapped in markdown
                    if "```json" in content:
                        content = content.split("```json")[1].split("```")[0].strip()
                    elif "```" in content:
                        content = content.split("```")[1].split("```")[0].strip()
                    
                    # Validate it's valid JSON
                    import json
                    json.loads(content)  # Will raise if invalid
                    return content
                except (json.JSONDecodeError, Exception) as e:
                    if attempt == max_retries - 1:
                        raise ValueError(f"Failed to generate valid JSON after {max_retries} attempts: {str(e)}")
                    continue
            
            raise ValueError("Failed to generate valid JSON")
        elif self.provider == "openai":
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at designing coding assignments. Output only valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=3000,
            )
            content = response.choices[0].message.content.strip()
            
            # Extract JSON if wrapped in markdown
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            return content
        else:
            # Stub for local model
            return self._generate_stub_response(request, citations)

    def _generate_stub_response(self, request: GenerateRequest, citations: list) -> str:
        """Generate a stub response for testing without LLM"""
        stub = {
            "task_title": f"Build a {request.domain} service with {request.stack[0]}",
            "context": {
                "problem_background": "Modern distributed systems require robust patterns.",
                "why_now": "As scale increases, reliability becomes critical.",
            },
            "requirements": {
                "must": [
                    "Implement REST API",
                    "Include error handling",
                    "Write unit tests",
                ],
                "should": ["Add logging", "Document API"],
                "could": ["Add metrics"],
            },
            "constraints": {
                "functional": ["Use " + request.stack[0]],
                "non_functional": [
                    "Handle 100 req/s",
                    "99% error-free",
                    "Log all errors",
                ],
                "out_of_scope": ["UI", "Auth"],
            },
            "api_spec": {
                "endpoints": [
                    {"method": "GET", "path": "/health", "description": "Health check"}
                ]
            },
            "data_spec": {
                "entities": [{"name": "Item", "fields": [{"name": "id", "type": "uuid"}]}],
                "sample_data": [{"id": "123"}],
            },
            "deliverables": ["README", "tests"],
            "rubric": [
                {"category": "correctness", "weight": 30, "what_to_check": ["Tests pass"]},
                {"category": "code_quality", "weight": 20, "what_to_check": ["Clean code"]},
                {"category": "reliability", "weight": 30, "what_to_check": ["Error handling"]},
                {"category": "docs", "weight": 20, "what_to_check": ["README complete"]},
            ],
            "follow_up_questions": ["Q1", "Q2", "Q3", "Q4", "Q5"],
            "citations": [c.model_dump() for c in citations[:3]],
        }
        return json.dumps(stub, indent=2)
