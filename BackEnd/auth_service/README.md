# Auth Service

인증 및 사용자 관리를 담당하는 마이크로서비스입니다.

## 기능

### 소셜 로그인 (동기 처리)
- Google 소셜 로그인
- Kakao 소셜 로그인
- Naver 소셜 로그인
- JWT 기반 토큰 인증

### 친구 추가 (Kafka 비동기 처리)
- Kafka를 통한 친구 요청 이벤트 발행
- 다른 서비스와의 느슨한 결합

## 디렉토리 구조

```
auth-service/
├── api/                    # API 라우터
│   ├── __init__.py
│   └── routes.py          # 엔드포인트 정의
├── message/               # 메시징 관련 (Kafka)
│   ├── __init__.py
│   ├── producer.py        # 친구 추가 이벤트 발행
│   └── consumer.py        # 친구 추가 이벤트 수신
├── models/                # 데이터베이스 모델
│   ├── __init__.py
│   └── base.py           # 베이스 모델
├── service/              # 비즈니스 로직
│   └── __init__.py
├── config.py             # 설정 파일
├── main.py              # FastAPI 애플리케이션 진입점
└── .env.example         # 환경 변수 예시
```

## 실행 방법

### 1. 환경 변수 설정
```bash
cp .env.example .env
# .env 파일을 열어 필요한 값들을 설정하세요
```

### 2. API 서버 실행 (터미널 1)
```bash
cd auth-service
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

또는

```bash
python main.py
```

### 3. Kafka Consumer 실행 (터미널 2)
```bash
cd auth-service
python -m message.consumer
```

> 💡 **API 서버와 Kafka Consumer는 독립적으로 실행됩니다.**  
> - 확장성과 안정성을 위해 별도 프로세스로 분리
> - Consumer 없이 API 서버만 실행해도 소셜로그인은 정상 동작

## API 엔드포인트

### 인증
- `POST /api/auth/login` - 일반 로그인
- `POST /api/auth/register` - 회원가입
- `POST /api/auth/logout` - 로그아웃
- `POST /api/auth/token/refresh` - 토큰 갱신
- `GET /api/auth/me` - 현재 사용자 정보

### 소셜 로그인
- `GET /api/auth/google` - Google 로그인
- `GET /api/auth/callback/google` - Google 콜백
- `GET /api/auth/kakao` - Kakao 로그인
- `GET /api/auth/callback/kakao` - Kakao 콜백
- `GET /api/auth/naver` - Naver 로그인
- `GET /api/auth/callback/naver` - Naver 콜백

### 친구 관리
- `POST /api/auth/friend/request` - 친구 추가 요청 (Kafka 사용)

## TODO
- [ ] 데이터베이스 연결 및 모델 구현
- [ ] 소셜 로그인 OAuth 로직 구현
- [ ] JWT 토큰 생성 및 검증 로직 구현
- [ ] 친구 추가 비즈니스 로직 구현
- [ ] Redis 세션 관리 구현

