# 빠른 테스트 가이드

## 🔍 사전 확인

1. **서비스 실행 확인**
   - ✅ chat-producer: `http://localhost:8001`
   - ✅ chat-consumer: 실행 중
   - ✅ media-producer: `http://localhost:8003`
   - ✅ Kafka: 실행 중

2. **환경 변수 확인**
   - chat-producer `.env`에 `MEDIA_BASE_URL=http://localhost:8003` 설정되어 있는지 확인

3. **DB 마이그레이션 확인**
   ```sql
   -- canvas_rooms에 file_url 컬럼이 있는지 확인
   DESCRIBE canvas_rooms;
   ```

## 🚀 테스트 실행

### 방법 1: 간단한 테스트 이미지 (권장)

```bash
cd BackEnd/chat/chat-producer
python test_image_message.py --project_id 1 --user_id 23
```

### 방법 2: 실제 이미지 파일

```bash
python test_image_message.py --project_id 1 --user_id 23 --image test.png
```

### 방법 3: 다른 프로젝트/사용자로 테스트

```bash
# 프로젝트 ID와 사용자 ID를 실제 DB의 값으로 변경
python test_image_message.py --project_id 2 --user_id 45
```

## 📊 예상 출력

```
✅ Socket.IO 서버 연결: http://localhost:8001
✅ 프로젝트 방 입장: project_id=1, user_id=23
📤 이미지 메시지 전송 중...
   - project_id: 1
   - user_id: 23
📸 이미지 처리 중: {'message': '이미지 처리 중...'}
✅ 새 메시지 수신: {...}
   - message_id: 123
   - canvas_id: 456
   - file_url: /media/23/xxx.png
✅ 테스트 완료
```

## 🔍 확인 사항

### 1. 각 서비스 로그 확인

**chat-producer 로그:**
```
✅ media-producer 업로드 완료: media_id=xxx, file_url=...
✅ Kafka 전송 완료: media_id=xxx
✅ Reply 이벤트 처리 완료: message_id=xxx, canvas_id=xxx
```

**chat-consumer 로그:**
```
📨 채팅 메시지 처리: {...}
✅ 메시지 저장 완료: project_id=1, sender_id=23, message_id=xxx
✅ MediaFile 저장 완료: id=xxx
✅ CanvasRoom 생성 완료: canvas_id=xxx, file_url=...
✅ Reply 이벤트 발행 완료: message_id=xxx
```

**media-producer 로그:**
```
파일이 성공적으로 업로드 됐습니다.
```

### 2. DB 확인

```sql
-- 최근 이미지 메시지 확인
SELECT m.message_id, m.content, m.message_type, m.canvas_id, m.created_at
FROM messages m
WHERE m.message_type = 'IMAGE'
ORDER BY m.created_at DESC
LIMIT 1;

-- MediaFile 확인
SELECT mf.media_id, mf.file_name, mf.file_url, mf.message_id
FROM media_files mf
ORDER BY mf.created_at DESC
LIMIT 1;

-- CanvasRoom 확인 (file_url 포함!)
SELECT cr.canvas_id, cr.media_id, cr.file_url, cr.project_id
FROM canvas_rooms cr
ORDER BY cr.created_at DESC
LIMIT 1;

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
LIMIT 1;
```

## ❌ 문제 해결

### "MEDIA_BASE_URL이 설정되지 않았습니다"
- `.env` 파일에 `MEDIA_BASE_URL=http://localhost:8003` 추가

### "media-producer 업로드 실패"
- media-producer 서버가 실행 중인지 확인
- 포트 번호 확인 (기본값: 8003)

### "Socket.IO 연결 실패"
- chat-producer 서버가 실행 중인지 확인
- 포트 번호 확인 (기본값: 8001)

### "Reply 이벤트를 받지 못함"
- Kafka 토픽 `chat-messages-reply` 확인
- chat-consumer가 정상 실행 중인지 확인
- chat-producer의 Reply consumer 로그 확인

### "CanvasRoom에 file_url이 NULL"
- DB 마이그레이션이 실행되었는지 확인
- chat-consumer 로그에서 file_url이 정상적으로 전달되는지 확인

## ✅ 성공 기준

1. ✅ Socket.IO 연결 성공
2. ✅ 이미지 메시지 전송 성공
3. ✅ `image_processing` 이벤트 수신
4. ✅ `new_message` 이벤트 수신 (message_id, canvas_id, file_url 포함)
5. ✅ DB에 Message, MediaFile, CanvasRoom 저장 확인
6. ✅ CanvasRoom의 file_url이 NULL이 아님

## 🎯 다음 단계

테스트가 성공하면 프론트엔드 연동 준비 완료!

