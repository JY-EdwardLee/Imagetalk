# PlayCon Backend

FastAPI 기반의 PlayCon 백엔드 API 서버입니다.

## 프로젝트 구조

```
backend/
├── app-consumer/                    # MicroService 명
│   ├── __init__.py
│   ├── main.py              # FastAPI 애플리케이션
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py          # 데이터베이스 연결
│   ├── models/              # SQLAlchemy 모델
│   │   ├── __init__.py
│   │   └── example.py
│   ├── schemas/             # Pydantic 스키마
│   │   ├── __init__.py
│   │   └── example.py
│   ├── api/                 # API 라우터 (router도 상관 없음음)
│   │   ├── __init__.py
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── api.py
│   │       └── endpoints/
│   │           ├── __init__.py
│   │           └── example.py
│   └── core/                # 핵심 기능
│       ├── __init__.py
│       ├── config.py            # 설정 관리
│       └── security.py
├── main.py                  # 애플리케이션 진입점
├── pyproject.toml          # 의존성 관리
└── .env.example            # 환경 변수 예시
```

### 운영 환경에서 DB 마이그레이션 예시 (Alembic)

1. Alembic 설치 및 초기화
- pyproject에 alembic 추가되어 있으니, 프로젝트 루트 AI/에서:
    uv run alembic init -t async alembic

2. alembic.ini, env.py 설정 (TODO)
- env.py에서 SQLAlchemy URL을 settings.DATABASE_URL로 읽도록 수정
- target_metadata에 Base.metadata 지정:
    from app.db.base import Base
    target_metadata = Base.metadata

3. 마이그레이션 생성
- auth만 스캔해 리비전 생성 (auth 폴더에 저장)
``` bash
    alembic -x service=auth revision -m "auth: add tables" --version-path migrations/auth --branch-label auth
```
- auth만 업그레이드
```bash
    alembic -x service=auth upgrade head
```
- 필요하면 전체(초기세팅 시) 한 번에 생성/업그레이드
```bash
    alembic revision -m "bootstrap all" --version-path migrations/auth
    alembic revision -m "bootstrap all" --version-path migrations/user
    alembic revision -m "bootstrap all" --version-path migrations/chat
    alembic upgrade head
```

4. 적용
- uv run alembic upgrade head


## 설치 및 실행

### 1. UV를 통한 의존성 설치

```bash
# uv 설치
pip install uv

# 의존성 설치
uv add
```

### 2. 환경 변수 설정

```bash
# .env.example을 .env로 복사하고 설정 수정
cp .env.example .env
```

### 3. 데이터베이스 마이그레이션

```bash
# Alembic을 통한 데이터베이스 마이그레이션
uv run alembic upgrade head
```

### 4. 서버 실행

```bash
# 개발 서버 실행 (자동 리로드)
uv run python main.py

# 또는 직접 uvicorn 실행
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API 문서

서버 실행 후 다음 URL에서 API 문서를 확인할 수 있습니다:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc