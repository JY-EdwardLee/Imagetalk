# PlayCon (Image Talk)

FastAPI 기반 마이크로서비스 백엔드와 React 기반 프론트엔드로 구성된 실시간 이미지·채팅 서비스입니다.
Kafka, Redis, MySQL, Socket.IO, AI 서버 등을 연동해 이미지 업로드·편집·공유 및 일정·북마크 기능을 제공합니다.

---

## 목차

1. 프로젝트 소개  
2. 주요 기능  
3. 아키텍처 개요  
4. 기술 스택  
5. 폴더 구조  
6. 로컬 실행 방법  
7. 배포/운영 구성  
8. 환경 변수  
9. DB 마이그레이션  
10. API 문서  
11. 주요 이슈 & 해결 전략

---

## 1. 프로젝트 소개

- **서비스명**: PlayCon / Image Talk  
- **설명**:  
  - 이미지/미디어 파일 업로드 및 공유  
  - 실시간 채팅 및 일정 관리  
  - AI 서버와 연동된 이미지/콘텐츠 관련 기능  
  - 마이크로서비스 아키텍처 기반으로 각 도메인을 분리 운영

---

## 2. 주요 기능

- **인증/유저 관리 (`auth-service`)**
  - 회원가입, 로그인, 유저 정보 수정/탈퇴
  - 아바타 이미지 저장

- **채팅 (`chat-producer`, `chat-consumer`)**
  - 실시간 텍스트/이미지 채팅
  - Socket.IO 기반 실시간 통신

- **미디어 관리 (`media-producer`, `media-consumer`)**
  - 이미지/미디어 파일 업로드 및 저장
  - 파일 메타데이터 관리 및 메시지와 연동

- **일정 관리 (`schedule-producer`, `schedule-consumer`)**
  - 일정 생성/수정/알림 처리

- **북마크 (`bookmark-service`)**
  - 콘텐츠 북마크 관리

- **집계/조회 (`query-service`)**
  - 여러 서비스 데이터를 모아 조회용 API 제공

- **AI 연동 (`ai-client`, `ai-server`)**
  - AI 서버와 통신하는 클라이언트 서비스
  - 이미지/텍스트 처리 관련 API

---

## 3. 아키텍처 개요

- **프론트엔드**  
  - React + Vite + TailwindCSS  
  - Socket.IO 클라이언트를 사용한 실시간 채팅  
  - Nginx를 통해 정적 파일 서빙

- **백엔드 (마이크로서비스)**  
  - 각 서비스는 FastAPI 기반 Python 애플리케이션  
  - Kafka 이벤트 기반 통신  
  - 인증/채팅/미디어/스케줄/북마크/쿼리/AI 등 도메인별 서비스 분리

- **인프라**  
  - `docker compose` 기반 로컬 개발 환경 (`compose.yml`)  
  - 운영용 `service.yml` (이미지 기반 배포)  
  - MySQL, Redis, Kafka, Nginx 등 공용 인프라 컨테이너

---

## 4. 기술 스택

- **Frontend**  
  - React 19, React Router 7  
  - Vite 7  
  - TailwindCSS 4  
  - Zustand (상태 관리)  
  - Socket.IO Client  
  - Konva / React-Konva (캔버스/이미지 편집)

- **Backend**  
  - Python + FastAPI  
  - SQLAlchemy, Pydantic  
  - Alembic (DB 마이그레이션)  
  - Kafka (이벤트 브로커)  
  - Redis (캐시/메시지 관리)

- **Infra / 기타**  
  - Docker, Docker Compose  
  - MySQL 8.0.34  
  - Redis  
  - Apache Kafka 4.0.1  
  - Nginx (리버스 프록시 및 정적 파일 서빙)  
  - Certbot (SSL 인증서)

---

## 5. 폴더 구조

```text
S13P31S101/
├── FrontEnd/              # React + Vite 프론트엔드
│   ├── package.json
│   └── src/ ...
├── BackEnd/               # FastAPI 기반 마이크로서비스 집합
│   ├── auth_service/
│   ├── chat/
│   ├── media/
│   ├── schedule/
│   ├── bookmark_service/
│   ├── query_service/
│   ├── AI/
│   └── README.md          # 백엔드 상세 README
├── compose.yml            # 로컬 개발/통합용 Docker Compose
├── service.yml            # 운영 환경(이미지 기반) Docker Compose
├── infra.yml              # 인프라 관련 설정
└── conf.d/                # Nginx 설정 (infra_gateway에서 사용)
```

백엔드 개별 서비스는 FastAPI 표준 구조를 따릅니다.

```text
app-service/
├── main.py                # FastAPI 애플리케이션 진입점
├── db/                    # DB 연결/세션
├── models/                # SQLAlchemy 모델
├── schemas/               # Pydantic 스키마
├── api/
│   ├── deps.py
│   └── v1/
│       ├── api.py
│       └── endpoints/
└── core/                  # 설정, 보안 등 코어 로직
    ├── config.py
    └── security.py
```

---

## 6. 로컬 실행 방법

### 6-1. 전체 서비스 (Docker Compose)

루트에서 다음 명령으로 전체 서비스를 한 번에 실행할 수 있습니다.

```bash
docker compose -f compose.yml up --build
```

- 포함 서비스:  
  - media-producer / media-consumer  
  - auth-service  
  - chat-producer / chat-consumer  
  - schedule-producer / schedule-consumer  
  - bookmark-service  
  - query-service  
  - ai-client / ai-server  
  - infra_mysql / infra_redis / infra_kafka  
  - infra_gateway (Nginx, 프론트엔드 정적 파일 서빙)

※ 최초 실행 전, 각 서비스 디렉터리에 필요한 `.env` 파일을 준비해야 합니다.

### 6-2. 프론트엔드 단독 개발

```bash
cd FrontEnd

# 패키지 설치
npm install

# 개발 서버 실행
npm run dev
```

### 6-3. 백엔드 서비스 개별 실행

각 서비스 디렉터리(예: `BackEnd/auth_service`)에서 FastAPI 앱을 실행합니다. (예시는 BackEnd/README 참고)

```bash
# uv 사용 예시
uv run python main.py
# 또는
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 7. 배포/운영 구성

운영 환경에서는 미리 빌드된 컨테이너 이미지를 사용합니다. (`service.yml`)

```bash
docker compose -f service.yml up -d
```

- 각 서비스는 Docker Registry에 업로드된 이미지를 사용합니다. (예: `hyobin96/auth-service-prod`)  
- 환경 변수는 서버의 `.env` 파일을 볼륨 마운트하여 전달합니다.  
  - 예: `/home/ubuntu/auth-service.env:/app/.env`
- 주요 볼륨:  
  - `media`: 업로드된 미디어 파일  
  - `avatar`: 유저 아바타 이미지

---

## 8. 환경 변수

각 서비스별 `.env` 파일이 필요하며, 대표적으로 다음 항목들이 포함됩니다.

- **공통**  
  - `TZ` – 시간대 설정 (예: `Asia/Seoul`)  
  - `DATABASE_URL` – MySQL 연결 문자열  
  - `KAFKA_BOOTSTRAP_SERVERS`  
  - `REDIS_URL`  
  - `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES` 등 인증 관련 키

- **auth-service**  
  - 아바타 저장 경로, JWT 설정 등

- **media-service**  
  - 미디어 파일 저장 경로, 최대 파일 크기 등

- **기타 서비스**  
  - 각 서비스 도메인에 맞는 외부 API 키/환경 설정

자세한 항목은 각 서비스 디렉터리의 `.env.example` 또는 `core/config.py` 등을 참고해서 설정합니다.

---

## 9. DB 마이그레이션

백엔드는 Alembic 기반 마이그레이션을 사용합니다. (자세한 내용은 `BackEnd/README.md` 참고)

1. **의존성 설치 (uv 사용)**

```bash
pip install uv
uv add
```

2. **Alembic 설정**

- `env.py`에서 `settings.DATABASE_URL`을 사용하도록 수정  
- `target_metadata`를 `Base.metadata`로 설정

```python
from app.db.base import Base

target_metadata = Base.metadata
```

3. **마이그레이션 생성 및 적용**

```bash
uv run alembic revision --autogenerate -m "init"
uv run alembic upgrade head
uv run alembic current
```

---

## 10. API 문서

각 FastAPI 서비스는 자체 Swagger/Redoc 문서를 제공합니다. (예시 포트)

- `auth-service`: `http://localhost:8085/docs`, `/redoc`  
- `chat-producer`: `http://localhost:8081/docs`  
- `media-producer`: `http://localhost:8083/docs`  
- 그 외 서비스: `http://localhost:{포트}/docs`

Nginx 게이트웨이 설정에 따라 통합 도메인 기반 경로가 추가될 수 있습니다.
