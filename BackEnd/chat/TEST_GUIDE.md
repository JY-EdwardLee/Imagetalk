# 이미지 메시지 테스트 가이드

프론트엔드 연동 전에 전체 플로우를 테스트하는 방법입니다.

## 사전 준비

### 1. DB 마이그레이션
```sql
-- canvas_rooms 테이블에 file_url 컬럼 추가
ALTER TABLE canvas_rooms 
ADD COLUMN file_url VARCHAR(255) NULL 
AFTER media_id;

-- 인덱스 추가 (선택사항)
CREATE INDEX idx_canvas_rooms_file_url ON canvas_rooms(file_url);
```

### 2. 환경 변수 설정 확인

#### chat-producer `.env`
```bash
MEDIA_BASE_URL=http://localhost:8003  # media-producer URL
KAFKA_BROKER_URL=localhost:9093
# ... 기타 설정
```

#### media-producer 서버 실행
- 포트: 8003 (또는 설정된 포트)
- `/api/media/producer/message/` 엔드포인트 동작 확인

#### chat-consumer 서버 실행
- Kafka consumer가 정상 작동하는지 확인

#### Kafka 서버 실행
- 토픽 자동 생성되지만, 수동으로 확인:
  ```bash
  kafka-topics --list --bootstrap-server localhost:9093
  # 확인할 토픽:
  # - chat-messages
  # - chat-messages-reply
  # - media-producer-topic
  ```

## 테스트 방법

### 방법 1: Python 스크립트 사용 (권장)

#### 설치
```bash
cd BackEnd/chat/chat-producer
pip install python-socketio aiohttp
```

#### 실행
```bash
# 테스트 이미지 (1x1 빨간 픽셀) 전송
python test_image_message.py --project_id 1 --user_id 23

# 실제 이미지 파일 전송
python test_image_message.py --project_id 1 --user_id 23 --image /path/to/image.png
```

#### 예상 로그 흐름
```
✅ Socket.IO 서버 연결: http://localhost:8001
✅ 프로젝트 방 입장: project_id=1
📤 이미지 메시지 전송 중...
📸 이미지 처리 중: {'message': '이미지 처리 중...'}
✅ media-producer 업로드 완료: media_id=xxx, file_url=/media/23/xxx.png
✅ Kafka 전송 완료: media_id=xxx
✅ 새 메시지 수신: {'message_id': 123, 'canvas_id': 456, ...}
✅ 테스트 완료
```

### 방법 2: Swagger UI에서 API 테스트

Socket.IO는 Swagger에서 직접 테스트할 수 없지만, 관련 API는 확인 가능:

1. **chat-producer**: `http://localhost:8001/docs`
   - `/api/chat/projects/{project_id}/messages` - 메시지 목록 확인
   - `/api/chat/projects/{project_id}/media-files` - 이미지 목록 확인

2. **media-producer**: `http://localhost:8003/api/media/docs`
   - `/api/media/producer/message/` - 직접 업로드 테스트

### 방법 3: 로그 모니터링

각 서비스의 로그를 확인하여 플로우 추적:

#### chat-producer 로그
```bash
# chat-producer 서버 로그에서 확인
✅ media-producer 업로드 완료: media_id=xxx, file_url=...
✅ Kafka 전송 완료: media_id=xxx
✅ Reply 이벤트 처리 완료: message_id=xxx, canvas_id=xxx
```

#### chat-consumer 로그
```bash
# chat-consumer 서버 로그에서 확인
📨 채팅 메시지 처리: {...}
✅ 메시지 저장 완료: project_id=1, sender_id=23, message_id=xxx
✅ MediaFile 저장 완료: id=xxx
✅ CanvasRoom 생성 완료: canvas_id=xxx, file_url=...
✅ Reply 이벤트 발행 완료: message_id=xxx
```

## 테스트 체크리스트

- [ ] DB에 `file_url` 컬럼이 추가되었는지 확인
- [ ] `MEDIA_BASE_URL` 환경 변수가 설정되었는지 확인
- [ ] media-producer 서버가 실행 중인지 확인
- [ ] chat-producer 서버가 실행 중인지 확인
- [ ] chat-consumer 서버가 실행 중인지 확인
- [ ] Kafka 서버가 실행 중인지 확인
- [ ] Socket.IO 연결이 성공하는지 확인
- [ ] 이미지 메시지 전송 후 응답을 받는지 확인
- [ ] DB에 Message, MediaFile, CanvasRoom이 저장되었는지 확인
- [ ] Reply 이벤트가 정상적으로 수신되는지 확인

## DB 확인 쿼리

```sql
-- 최근 이미지 메시지 확인
SELECT m.message_id, m.content, m.message_type, m.canvas_id, m.created_at
FROM messages m
WHERE m.message_type = 'IMAGE'
ORDER BY m.created_at DESC
LIMIT 5;

-- MediaFile 확인
SELECT mf.media_id, mf.file_name, mf.file_url, mf.message_id, mf.created_at
FROM media_files mf
ORDER BY mf.created_at DESC
LIMIT 5;

-- CanvasRoom 확인 (file_url 포함)
SELECT cr.canvas_id, cr.media_id, cr.file_url, cr.project_id, cr.created_at
FROM canvas_rooms cr
ORDER BY cr.created_at DESC
LIMIT 5;

-- 전체 플로우 확인 (JOIN)
SELECT 
    m.message_id,
    m.content as message_content,
    m.message_type,
    mf.file_name,
    mf.file_url,
    cr.canvas_id,
    cr.file_url as canvas_file_url
FROM messages m
LEFT JOIN media_files mf ON m.message_id = mf.message_id
LEFT JOIN canvas_rooms cr ON cr.media_id = mf.media_id
WHERE m.message_type = 'IMAGE'
ORDER BY m.created_at DESC
LIMIT 5;
```

## 문제 해결

### 1. "MEDIA_BASE_URL이 설정되지 않았습니다"
- `.env` 파일에 `MEDIA_BASE_URL=http://localhost:8003` 추가

### 2. "media-producer 업로드 실패"
- media-producer 서버가 실행 중인지 확인
- 네트워크 연결 확인
- media-producer 로그 확인

### 3. "Reply 이벤트를 받지 못함"
- Kafka 토픽 `chat-messages-reply`가 생성되었는지 확인
- chat-consumer가 정상 실행 중인지 확인
- chat-producer의 Reply consumer가 시작되었는지 확인

### 4. "CanvasRoom에 file_url이 NULL"
- DB 마이그레이션이 실행되었는지 확인
- chat-consumer 로그에서 file_url이 정상적으로 전달되는지 확인

## 다음 단계

테스트가 성공하면:
1. 프론트엔드에서 Socket.IO로 이미지 전송
2. `new_message` 이벤트 수신하여 UI 업데이트
3. `file_url`을 사용하여 이미지 표시

