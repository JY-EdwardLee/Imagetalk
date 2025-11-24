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
- 스캔해 리비전 생성 (auth 폴더에 저장)
``` bash
    uv run alembic revision --autogenerate -m "{name of migration}" <- {name of migration} 여기는 직접 입력
```

4. 업그레이드
```bash
    uv run alembic upgrade head
```

5. 현재 마이그레이션 확인
```bash
    uv run alembic current
```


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



## 이슈
### 개발 관련
1. 유저 업데이트 및 탈퇴 시, 연관 테이블 조회 과정에서 500 에러 발생
    - 원인 : Micro-service 형식으로 각 DB 테이블 간 외래키 제약조건 없는 상황
    - 해결 : 유저 이벤트 Topic 발행으로, 각 서비스에서 해당 토픽 구독하여, DB 업데이트하는 비즈니스 로직 작성

2. 채팅창 내 미디어파일 1MB 초과 시 전송 에러 발생
    - 원인 : SocketIO에 파일을 담아서 전송 시, 파일 크기 제한 발생
    - 해결1 : SocketIO 메시지 크기 제한 해제 설정
    ``` python
    sio = socketio.AsyncServer(
    cors_allowed_origins="*",
    logger=False,  # 배포 환경에서는 로그 비활성화
    engineio_logger=False,  # 배포 환경에서는 로그 비활성화
    async_mode='asgi',
    client_manager=None,  # Redis 사용 안 함
    max_http_buffer_size=1024 * 1024 * 10  # 10MB
    )
    ```

2-1. SocketIO로 파일 전송 시, 메모리 과다 사용 가능성 발견 서버 부하
    - 해결 : 파일 업로드 시점에 미디어 파일 저장 API 호출 후, SocketIO로 파일 메타데이터 저장한 다음 URL 브로드캐스트
    - 로직 : 유저 업로드 -> 미디어 파일 저장 API 호출 -> Message_id Null로 파일 메타데이터 저장 -> SocketIO에서 Redis로 메시지 ID 생성(MYSQL과 동기화) -> Message_id 업데이트 -> SocketIO로 메시지 ID 브로드캐스트