# 환경 변수 설정 가이드

## 로컬 개발 환경

### .env 파일 생성 (BackEnd/chat/.env)

```env
# Kafka 설정
# - 로컬 개발: localhost:9093 (로컬 Kafka)
# - 배포 환경: infra_kafka:9092 (서버 Kafka)
KAFKA_BROKER_URL=localhost:9093

# MySQL 설정
# - 로컬 개발: localhost:3306 (로컬 MySQL)
# - 배포 환경: infra_mysql:3306 (서버 MySQL)
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=green78!
DB_NAME=playcon
DB_CHARSET=utf8mb4

# Redis 설정
# - 로컬 개발: localhost:6379 (로컬 Redis)
# - 배포 환경: infra_redis:6379 (서버 Redis)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0
```

## 배포 환경 (Jenkins Credentials)

### chat-producer-dev

```env
KAFKA_BROKER_URL=infra_kafka:9092
DB_HOST=infra_mysql
DB_PORT=3306
DB_USER=root
DB_PASSWORD=cKXBB57OSG
DB_NAME=s101
DB_CHARSET=utf8mb4
REDIS_HOST=infra_redis
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0
```

### chat-consumer-dev

```env
KAFKA_BROKER_URL=infra_kafka:9092
DB_HOST=infra_mysql
DB_PORT=3306
DB_USER=root
DB_PASSWORD=cKXBB57OSG
DB_NAME=s101
DB_CHARSET=utf8mb4
REDIS_HOST=infra_redis
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0
```

## Redis 실행 방법

### 방법 1: Docker로 Redis 실행

```bash
# Redis 컨테이너 실행
docker run -d --name redis-local -p 6379:6379 redis:latest

# Redis 상태 확인
docker ps | findstr redis

# Redis 중지
docker stop redis-local

# Redis 삭제
docker rm redis-local
```

### 방법 2: Docker Compose로 Redis 실행

```bash
# redis-compose.yml 파일 사용
docker compose -f redis-compose.yml up -d

# Redis 중지
docker compose -f redis-compose.yml down
```

### 방법 3: Windows에서 Redis 직접 설치

1. Redis for Windows 다운로드
2. redis-server.exe 실행
3. 기본 포트: 6379

## 연결 테스트

### Redis 연결 테스트

```bash
# Redis CLI로 연결 테스트
docker exec -it redis-local redis-cli ping
# 응답: PONG
```

### Python에서 Redis 연결 테스트

```python
import redis
r = redis.Redis(host='localhost', port=6379, db=0)
print(r.ping())  # True
```
