# Media Consumer Service

Kafka 메시지를 소비하는 독립적인 Consumer 서비스입니다.

## 구조

```
media-consumer/
├── consumer_script.py      # 독립 실행 Consumer 스크립트
├── main.py                # FastAPI 서버 (API 전용)
├── core/
│   └── config.py          # 설정 관리
├── services/              # (기존 폴링 로직 제거됨)
├── Dockerfile
├── requirements.txt
└── README.md
```

## 서비스 분리

### 1. **media-consumer-api** 
- **역할**: HTTP API 서버
- **포트**: 8086
- **기능**: 헬스체크, 기본 API 엔드포인트

### 2. **media-consumer-worker**
- **역할**: Kafka 메시지 소비
- **기능**: 지속적인 메시지 폴링 및 처리

## 실행 방법

### Docker Compose로 실행 (권장)

```bash
# 전체 서비스 시작
docker-compose up -d

# 특정 서비스만 시작
docker-compose up -d media-consumer-api media-consumer-worker
```

### 개별 실행

#### 1. API 서버 실행
```bash
cd media-consumer
uvicorn main:app --host 0.0.0.0 --port 8080
```

#### 2. Consumer 워커 실행
```bash
cd media-consumer
python consumer_script.py
```

## 환경 설정

### 환경 변수 (.env 파일)
```env
KAFKA_BROKER_URL=kafka:9092
KAFKA_TOPIC=media-topic
PRODUCER_CLIENT_ID=media-consumer-client
KAFKA_ADMIN_CLIENT=media-consumer-admin-client
```

## API 엔드포인트

- `GET /` - 서비스 상태 확인
- `GET /health` - 헬스체크

## Consumer 동작

### 메시지 처리
- **토픽**: `media-topic`
- **그룹 ID**: `media-consumer-client`
- **오프셋**: `earliest` (처음부터 읽기)
- **자동 커밋**: 활성화

### 종료 방법
- **Ctrl+C**: Graceful shutdown
- **Docker**: `docker-compose down`

## 로그 확인

```bash
# API 서버 로그
docker-compose logs -f media-consumer-api

# Consumer 워커 로그
docker-compose logs -f media-consumer-worker

# 전체 로그
docker-compose logs -f
```

## 개발 가이드

### 메시지 처리 로직 수정
`consumer_script.py`의 `process_message()` 함수를 수정하여 비즈니스 로직을 구현하세요.

```python
def process_message(message):
    """메시지 처리 로직"""
    try:
        data = json.loads(message.value)
        msg_content = data.get("message", "")
        
        # 여기에 실제 처리 로직 추가
        # 예: 데이터베이스 저장, 외부 API 호출 등
        
    except Exception as e:
        print(f"메시지 처리 중 오류: {e}")
```

## 트러블슈팅

### Consumer가 메시지를 받지 못하는 경우
1. Kafka 브로커 연결 확인
2. 토픽 존재 여부 확인
3. Producer에서 메시지 전송 확인

### 서비스 재시작
```bash
docker-compose restart media-consumer-worker
```
