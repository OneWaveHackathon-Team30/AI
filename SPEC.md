# RAG 기반 "실무형 개발 과제 생성 봇" (Python) - MVP SPEC

## 0. 목표
- 공식 개발 테크 블로그(whitelist 도메인)에서 수집한 문서를 기반으로 RAG를 수행한다.
- RAG 결과(근거) + 프롬프트 템플릿으로 "실제 기업이 낼 법한 실무형 개발 과제"를 생성한다.
- 출력에는 반드시 출처(citation: url + 문서 메타)를 포함한다.

---

## 1. MVP 범위
### 반드시(Must)
1) 문서 수집/정제/청킹/저장 파이프라인
2) 벡터 검색 기반 RAG (top-k)
3) 과제 생성 API (FastAPI)
4) 결과에 출처 포함 (근거 문서 URL, 제목, 발행일, 회사명)
5) 재현 가능(로컬에서 end-to-end 실행) + 테스트 최소 5개

### 하면 좋음(Should)
- Hybrid 검색(BM25 + vector) 또는 rerank
- 과제 템플릿(JSON Schema) 검증
- 관리자용: 소스 도메인 whitelist 관리

### 제외(Won't)
- 사용자 제출물 채점/코드 리뷰
- 로그인/결제/권한 시스템

---

## 2. 아키텍처 개요
- ingest/ : 문서 수집 → 정제 → 청킹 → 임베딩 → 벡터DB 적재
- api/ : FastAPI 서버
- rag/ : retrieval, prompt assembly, citation builder
- models/ : Pydantic schema (Request/Response + JSON Schema)
- storage/ : SQLite(메타) + FAISS(벡터) (MVP), 추후 pgvector로 교체 가능
- tests/ : pytest 기반 단위/통합 테스트

---

## 3. 기술 스택
- Python 3.11+
- FastAPI + Uvicorn
- Pydantic v2
- Requests + BeautifulSoup4 (또는 trafilatura) : 크롤링/본문 추출
- FAISS (또는 Chroma) : 벡터 인덱스
- Sentence Transformers (로컬 임베딩) 또는 OpenAI 임베딩(옵션)
- Pytest

> NOTE: LLM 호출은 provider 추상화로 분리해서, openai/anthropic/local 모델 교체 가능하게 설계.

---

## 4. 데이터 소스 정책 (중요)
### 4.1 화이트리스트 도메인만 허용
- 초기 whitelist 예시(변경 가능):
  - aws.amazon.com
  - cloudflare.com
  - netflixtechblog.com
  - eng.uber.com
  - stripe.com
  - d2.naver.com
  - tech.kakao.com
  - engineering.linecorp.com

### 4.2 저장할 메타데이터
- company (추론 불가 시 "unknown")
- domain
- url (canonical)
- title
- published_at (없으면 null)
- tags (있으면)
- fetched_at
- content_hash (중복 제거)
- chunk_id, chunk_text, chunk_index

---

## 5. 청킹(Chunking) 규칙
- 기본: 300~600 토큰 수준(대략 1200~2500 chars)으로 분할
- 문단/헤딩 경계를 최대한 유지
- 너무 짧은 chunk(<300 chars)는 인접 chunk와 병합
- chunk마다:
  - chunk_text
  - chunk_index
  - doc_id
  - section_heading (가능하면)

---

## 6. RAG 검색 규칙
- 입력: (role, level, stack, domain, focus)
- retrieval:
  - vector top_k = 8 (기본)
  - optional: keyword filter(스택 키워드)로 후보군 축소
- 출력 컨텍스트:
  - 상위 5~8개 chunk를 사용
  - 각 chunk는 citation 메타 포함

---

## 7. 과제 생성 포맷 (JSON)
### 7.1 Generate Request
POST /generate
{
  "role": "backend",
  "level": "junior",
  "stack": ["python", "fastapi", "postgres"],
  "domain": "payments",
  "focus": ["reliability", "observability"],
  "time_limit_hours": 6
}

### 7.2 Generate Response (반드시 이 구조)
{
  "task_title": "...",
  "context": {
    "problem_background": "...",
    "why_now": "..."
  },
  "requirements": {
    "must": ["..."],
    "should": ["..."],
    "could": ["..."]
  },
  "constraints": {
    "functional": ["..."],
    "non_functional": ["..."],
    "out_of_scope": ["..."]
  },
  "api_spec": {
    "endpoints": [
      {"method":"GET","path":"/...","description":"..."}
    ]
  },
  "data_spec": {
    "entities": [{"name":"...","fields":[{"name":"id","type":"uuid"}]}],
    "sample_data": [{"...":"..."}]
  },
  "deliverables": ["README", "Dockerfile(optional)", "tests", "design.md"],
  "rubric": [
    {"category":"correctness","weight":30,"what_to_check":["..."]},
    {"category":"code_quality","weight":20,"what_to_check":["..."]},
    {"category":"reliability","weight":30,"what_to_check":["..."]},
    {"category":"docs","weight":20,"what_to_check":["..."]}
  ],
  "follow_up_questions": ["...","...","...","...","..."],
  "citations": [
    {"company":"...", "title":"...", "url":"...", "published_at":"YYYY-MM-DD", "used_for":"context/constraints/etc"}
  ]
}

### 7.3 생성 품질 규칙 (Hard Rules)
- 출력에 "citations"는 최소 3개 이상 포함.
- context/constraints는 citations 근거 없이 주장하면 안됨.
- requirements는 테스트 가능해야 함(모호한 문장 금지: '적절히', '최대한').
- non_functional에 최소 3개 포함(예: latency, error handling, retry, idempotency, logging).

---

## 8. 프롬프트 구성 (3단계)
### 단계 A: 근거 요약 (RAG chunk -> evidence summary)
- 입력: retrieved chunks(+meta)
- 출력: 사실 기반 bullet 요약 + 어떤 섹션에 쓰면 좋은지 태깅

### 단계 B: 과제 생성
- 입력: user intent + evidence summary
- 출력: 7.2 JSON 구조

### 단계 C: 검수/수정
- 입력: 생성된 JSON
- 체크: 누락/모순/테스트 불가능 문장/출처 부족
- 출력: 수정된 JSON + 간단한 issues 리스트(optional)

---

## 9. 구현 요구사항
### 9.1 디렉토리 구조
- src/
  - api/main.py
  - api/routes.py
  - ingest/crawl.py
  - ingest/extract.py
  - ingest/chunk.py
  - rag/retrieve.py
  - rag/prompt.py
  - rag/generate.py
  - rag/citations.py
  - storage/meta_db.py
  - storage/vector_index.py
  - models/schemas.py
  - config.py
- tests/
  - test_chunking.py
  - test_retrieval.py
  - test_generate_schema.py
  - test_citations.py
  - test_api_integration.py

### 9.2 환경 변수
- LLM_PROVIDER=openai|local
- OPENAI_API_KEY=...
- EMBEDDING_PROVIDER=sentence_transformers|openai
- DATA_DIR=./data

### 9.3 CLI
- python -m ingest --seed_urls seeds.txt
- python -m api

---

## 10. Acceptance Criteria
- seeds.txt에 5개 URL 넣고 ingest 실행하면:
  - SQLite에 doc/chunk 메타 저장됨
  - FAISS 인덱스 생성됨
- POST /generate 호출 시:
  - JSON schema에 맞는 응답 반환
  - citations 최소 3개 포함
- pytest 통과

---

## 11. Copilot 작업 지시
1) 위 구조대로 프로젝트 스캐폴딩 생성
2) ingest 파이프라인 구현(간단 버전)
3) 벡터 인덱스(FAISS) 구현 + retrieval 함수 구현
4) generate 엔드포인트 구현(LLM 호출은 stub 가능)
5) 스키마 검증 + 테스트 작성
6) README에 로컬 실행 방법 문서화