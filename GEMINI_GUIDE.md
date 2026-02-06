# Gemini API 사용 가이드

## 1. API 키 발급

1. https://aistudio.google.com/app/apikey 방문
2. "Create API Key" 클릭
3. API 키 복사

## 2. 환경 설정

`.env` 파일 생성:

```bash
# .env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-actual-api-key-here
GEMINI_MODEL=gemini-1.5-flash
```

## 3. 사용 가능한 Gemini 모델

- `gemini-2.5-flash` (권장) ⚡ 최신, 가장 빠르고 효율적
- `gemini-2.0-flash` - 이전 버전 Flash 모델
- `gemini-2.5-pro` - 고품질, 복잡한 작업에 적합
- `gemini-pro-latest` - 최신 Pro 모델

모델 변경:
```bash
# .env
GEMINI_MODEL=gemini-2.5-flash
```

## 4. 실행

```bash
# 1. 가상환경 활성화
source venv/bin/activate

# 2. 문서 수집
python -m src.ingest --seed_urls seeds.txt

# 3. API 서버 시작
python -m src.api.main

# 4. 과제 생성 (다른 터미널에서)
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "role": "backend",
    "level": "junior",
    "stack": ["python", "fastapi"],
    "domain": "payments",
    "focus": ["reliability"],
    "time_limit_hours": 6
  }'
```

## 5. 비용 참고

Gemini 2.5 Flash (권장):
- 입력: 무료 (일일 한도 내)
- 출력: 무료 (일일 한도 내)
- 한도 초과 시: 매우 저렴한 유료 요금

자세한 정보: https://ai.google.dev/pricing

## 6. OpenAI로 전환 (선택사항)

OpenAI를 사용하려면:

```bash
# .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4
```

## 7. 트러블슈팅

**"GEMINI_API_KEY not set" 에러:**
- `.env` 파일이 프로젝트 루트에 있는지 확인
- API 키가 정확한지 확인

**Rate limit 에러:**
- API 키의 할당량 확인
- 요청 빈도 줄이기

**모델 접근 불가 에러:**
- API 키가 해당 모델에 접근 권한이 있는지 확인
- gemini-1.5-flash는 대부분 무료로 사용 가능
