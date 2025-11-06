# Kafka Consumer 상태 확인 가이드

## 문제: MySQL 저장이 안됨

Kafka 전송은 성공하는데 MySQL 저장 로그가 없으면:
→ **chat-consumer가 메시지를 받지 못하고 있습니다**

## 1. chat-consumer 서비스 실행 확인

### 방법 A: 프로세스 확인
```bash
# Windows
tasklist | findstr python
# 또는
Get-Process | Where-Object {$_.ProcessName -like "*python*"}

# Linux/Mac
ps aux | grep chat-consumer
```

### 방법 B: API 확인
```bash
# chat-consumer 헬스 체크
curl http://localhost:8002/consumer/health

# Consumer 상태 확인
curl http://localhost:8002/consumer/status
```

### 방법 C: 로그 확인
chat-consumer 서비스의 시작 로그 확인:
```
✅ Kafka Consumer 시작 성공
📡 구독 토픽: chat-messages, user-events, canvas-events
✅ 할당된 파티션: [...]
🔄 메시지 처리 루프 시작
```

## 2. Kafka 메시지 수신 확인

chat-consumer 로그에서 다음을 확인:
```
📨 메시지 수신: topic=canvas-events, partition=0, offset=X
✅ canvas-events 토픽으로 라우팅
🎨 캔버스 이벤트 수신: event_type=canvas_object_created
```

**이 로그가 없으면:** Consumer가 메시지를 받지 못함

## 3. 가능한 원인

### 원인 A: chat-consumer 서비스가 실행되지 않음
- 해결: chat-consumer 서비스 시작
- 확인: `http://localhost:8002/consumer/health` 접속

### 원인 B: Kafka 브로커 연결 실패
- 확인: 로그에 `❌ Kafka Consumer 시작 실패` 메시지
- 해결: Kafka 브로커 URL 확인

### 원인 C: 파티션 할당 실패
- 확인: 로그에 `❌ 할당된 파티션이 없습니다!` 메시지
- 해결: Kafka 그룹 조인 문제, 브로커 재시작 등

### 원인 D: Consumer Group 문제
- 확인: 다른 Consumer가 같은 그룹으로 실행 중일 수 있음
- 해결: Consumer Group ID 확인

## 4. 즉시 확인할 것

1. **chat-consumer 서비스 실행 여부**
   - 포트 8002에서 실행 중인지 확인
   - `http://localhost:8002/consumer/health` 접속 테스트

2. **chat-consumer 로그 확인**
   - Consumer 시작 로그 확인
   - 메시지 수신 로그 확인

3. **Kafka 브로커 상태**
   - Kafka가 실행 중인지 확인
   - 토픽이 존재하는지 확인

## 5. 테스트 방법

### Consumer 수동 재시작
```bash
# API로 재시작
curl -X POST http://localhost:8002/consumer/restart
```

### Consumer 상태 조회
```bash
curl http://localhost:8002/consumer/stats
```

응답 예시:
```json
{
  "status": "running",
  "stats": {
    "total_processed": 0,
    "canvas_events": 0,
    "errors": 0
  }
}
```

