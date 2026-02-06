from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime
from typing import Literal


# ===== Document Metadata =====
class DocumentMetadata(BaseModel):
    company: str = "unknown"
    domain: str
    url: str
    title: str
    published_at: datetime | None = None
    tags: list[str] = []
    fetched_at: datetime
    content_hash: str


class ChunkMetadata(BaseModel):
    chunk_id: str
    doc_id: str
    chunk_text: str
    chunk_index: int
    section_heading: str | None = None


# ===== Generate Request/Response =====
class GenerateRequest(BaseModel):
    role: str = Field(..., description="e.g., backend, frontend, devops")
    level: Literal["junior", "mid", "senior"] = "junior"
    stack: list[str] = Field(..., description="e.g., ['python', 'fastapi', 'postgres']")
    domain: str = Field(..., description="e.g., payments, auth, observability")
    focus: list[str] = Field(default=[], description="e.g., ['reliability', 'observability']")
    time_limit_hours: int = Field(default=6, ge=1, le=24)


class Context(BaseModel):
    problem_background: str
    why_now: str


class Requirements(BaseModel):
    must: list[str]
    should: list[str]
    could: list[str]


class Constraints(BaseModel):
    functional: list[str]
    non_functional: list[str]
    out_of_scope: list[str]


class Endpoint(BaseModel):
    method: str
    path: str
    description: str
    request: dict | None = None
    response: dict | None = None


class ApiSpec(BaseModel):
    endpoints: list[Endpoint]


class Field_(BaseModel):
    name: str
    type: str
    description: str | None = None


class Entity(BaseModel):
    name: str
    fields: list[Field_]


class DataSpec(BaseModel):
    entities: list[Entity]
    sample_data: list[dict]


class RubricItem(BaseModel):
    category: str
    weight: int
    what_to_check: list[str]


class Citation(BaseModel):
    company: str
    title: str
    url: str
    published_at: str | None = None
    used_for: str


class GenerateResponse(BaseModel):
    task_title: str
    context: Context
    requirements: Requirements
    constraints: Constraints
    api_spec: ApiSpec
    data_spec: DataSpec
    deliverables: list[str]
    rubric: list[RubricItem]
    follow_up_questions: list[str]
    citations: list[Citation] = Field(
        ..., min_length=3, description="Must include at least 3 citations"
    )
