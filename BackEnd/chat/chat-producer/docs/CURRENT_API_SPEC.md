# 📚 PlayCon Chat API 명세서 (현재 구현 상태)

**버전**: 1.0.0  
**기준일**: 2025-10-28  
**Base URL**: `http://localhost:8001` (로컬), `https://dev.ssafy-playcon.co.kr` (배포)

---

## 📌 **현재 구현 상태**

### ✅ **완료된 기능**

- **REST API**: 채팅 메시지 조회, 프로젝트 멤버 조회
- **WebSocket**: 실시간 채팅
- **Kafka**: 메시지 큐잉
- **DB 저장**: chat_messages 테이블에 저장

### ❌ **아직 미구현**

- 캔버스 API (구조만 있음, 로직 미완성)
- 이미지 업로드 API
- 메시지 수정/삭제 API

---

## 1. 채팅 API

### 1.1 채팅방 목록 조회

**엔드포인트**: `GET /chatrooms`

**설명**: 사용자가 속한 모든 채팅방 목록을 조회합니다. 각 채팅방의 최근 메시지와 기본 정보를 포함합니다.

**파라미터**:

- `user_id` (query, required): 사용자 ID

**응답 예시**:

```json
{
  "status": "success",
  "user_id": 4,
  "chatrooms": [
    {
      "project_id": 1,
      "project_name": "프로젝트 A",
      "project_description": "설명",
      "owner_id": 4,
      "member_count": 5,
      "last_message": {
        "message_id": 123,
        "sender_id": 4,
        "content": "안녕하세요",
        "message_type": "TEXT",
        "canvas_id": null,
        "created_at": "2025-01-28T10:30:00"
      },
      "has_image": false,
      "unread_count": 3,
      "joined_at": "2025-01-28T09:00:00"
    },
    {
      "project_id": 2,
      "project_name": "프로젝트 B",
      "project_description": "이미지 프로젝트",
      "owner_id": 5,
      "member_count": 3,
      "last_message": {
        "message_id": 124,
        "sender_id": 5,
        "content": "이미지 업로드",
        "message_type": "IMAGE",
        "canvas_id": 456,
        "created_at": "2025-01-28T11:00:00"
      },
      "has_image": true,
      "unread_count": 0,
      "joined_at": "2025-01-28T08:00:00"
    }
  ],
  "total_count": 2
}
```

**응답 필드 설명**:

- `project_id`: 프로젝트(채팅방) ID
- `project_name`: 프로젝트 이름
- `project_description`: 프로젝트 설명
- `owner_id`: 프로젝트 소유자 ID
- `member_count`: 멤버 수
- `last_message`: 최근 메시지 정보 (없으면 `null`)
- `has_image`: 최근 메시지가 이미지인지 여부
- `unread_count`: 읽지 않은 메시지 개수 (현재는 0으로 고정)
- `joined_at`: 사용자가 프로젝트에 참여한 시간

**정렬**: 최근 메시지 시간순으로 내림차순 정렬

**테이블**: `project_members`, `projects`, `messages`

---

### 1.2 채팅 메시지 조회

**엔드포인트**: `GET /chat/projects/{project_id}/messages`

**설명**: 채팅방의 이전 메시지를 조회합니다. **실제 DB의 `messages` 테이블에서 조회**합니다.

**파라미터**:

- `project_id` (path, required): 프로젝트 ID

**응답 예시**:

```json
{
  "status": "success",
  "project_id": 1,
  "messages": [
    {
      "message_id": 1,
      "sender_id": 123,
      "content": "안녕하세요",
      "message_type": "TEXT",
      "canvas_id": null,
      "is_updated": false,
      "created_at": "2025-10-28T13:20:00",
      "updated_at": null
    },
    {
      "message_id": 2,
      "sender_id": 123,
      "content": "이미지 업로드",
      "message_type": "IMAGE",
      "canvas_id": 456,
      "is_updated": false,
      "created_at": "2025-10-28T13:25:00",
      "updated_at": null,
      "media": {
        "media_id": 789,
        "file_name": "image.png",
        "file_url": "https://example.com/image.png",
        "version": 1
      }
    }
  ],
  "count": 2
}
```

**응답 필드 설명**:

- `message_id`: 메시지 고유 ID
- `sender_id`: 발신자 사용자 ID
- `content`: 메시지 내용
- `message_type`: 메시지 타입 (`TEXT`, `IMAGE`, `NOTICE`)
- `canvas_id`: 캔버스 ID (이미지 메시지인 경우, 텍스트 메시지는 `null`)
- `is_updated`: 메시지 수정 여부
- `created_at`: 생성 시간
- `updated_at`: 수정 시간
- `media`: 이미지 메시지인 경우 미디어 정보 (선택적)

**프론트엔드 구분 로직**:

```javascript
// 텍스트 메시지
if (message.message_type === "TEXT" && message.canvas_id === null) {
  // 텍스트 메시지 표시
}

// 이미지 메시지 (캔버스 페이지 이동 가능)
if (message.message_type === "IMAGE" && message.canvas_id !== null) {
  // 이미지 클릭 시 캔버스 페이지로 이동: /canvas/{canvas_id}
}
```

**테이블**: `messages` (대소문자 구분)

---

### 1.3 프로젝트 멤버 조회

**엔드포인트**: `GET /chat/projects/{project_id}/members`

**설명**: 프로젝트에 등록된 **모든 멤버**를 조회합니다 (접속 여부 무관).

**파라미터**:

- `project_id` (path, required): 프로젝트 ID

**응답 예시**:

```json
{
  "status": "success",
  "project_id": 1,
  "members": [
    {
      "user_id": 123,
      "role": "OWNER",
      "joined_at": "2025-10-28T08:00:00",
      "user_info": {
        "name": "홍길동",
        "nickname": "gil-dong",
        "profile_image": "https://...",
        "email": "hong@example.com"
      }
    },
    {
      "user_id": 456,
      "role": "MEMBER",
      "joined_at": "2025-10-28T09:00:00",
      "user_info": {
        "name": "김철수",
        "nickname": "chul-soo",
        "profile_image": "https://...",
        "email": "kim@example.com"
      }
    }
  ],
  "member_count": 2
}
```

**테이블**: `project_members`, `users`

---

### 1.4 테스트용 메시지 전송

**엔드포인트**: `POST /chat/send-message`

**설명**: Kafka를 통해 메시지를 전송합니다 (테스트용).

**파라미터**:

- `user_id` (query, required): 사용자 ID
- `project_id` (query, required): 프로젝트 ID
- `content` (query, required): 메시지 내용

**예시**:

```bash
POST /chat/send-message?user_id=123&project_id=1&content=안녕하세요
```

**응답**:

```json
{
  "message": "메시지가 백그라운드에서 전송됩니다.",
  "status": "success",
  "user_id": 123,
  "project_id": 1,
  "content": "안녕하세요"
}
```

---

### 1.4 서비스 정보 조회

**엔드포인트**: `GET /chat/`

**응답**:

```json
{
  "service": "Chat Service (Project-based)",
  "status": "running",
  "port": 8001,
  "active_connections": 0,
  "active_projects": 0,
  "kafka_topics": ["chat-messages", "user-events", "system-events"]
}
```

---

### 1.5 헬스 체크

**엔드포인트**: `GET /chat/health`

**응답**:

```json
{
  "status": "healthy",
  "active_connections": 0,
  "active_projects": 0,
  "projects": []
}
```

---

## 2. WebSocket API

### 2.1 실시간 채팅

**엔드포인트**: `WS /ws?user_id={user_id}&project_id={project_id}`

**설명**: 실시간 채팅을 위한 WebSocket 연결입니다.

**연결 예시**:

```javascript
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
```

**메시지 전송**:

```json
{
  "type": "message",
  "content": "안녕하세요!"
}
```

**수신 메시지 타입**:

- `connection_established`: 연결 성공
- `message`: 채팅 메시지
- `user_joined`: 사용자 입장 알림
- `user_left`: 사용자 퇴장 알림
- `pong`: Ping 응답

**동작 흐름**:

1. WebSocket 연결 시 Kafka로 `user_joined` 이벤트 전송
2. 메시지 전송 시 Kafka로 `chat-messages` 토픽에 전송
3. chat-consumer가 Kafka에서 받아서 DB(`messages` 테이블)에 저장
4. 같은 채팅방의 모든 사용자에게 실시간 브로드캐스트

---

## 3. 데이터 흐름

### 메시지 전송 흐름

```
[프론트엔드] → WebSocket → [chat-producer]
                                      ↓
                                   [Kafka]
                                      ↓
                              [chat-consumer]
                                      ↓
                                  [MySQL DB]
                               (messages 테이블)
```

### 실제 DB 테이블

- **`messages`** (대소문자 구분): 채팅 메시지 저장

  - `message_id`, `project_id`, `sender_id`, `content`, `message_type`, `created_at` 등

- **`chat_messages`** (다른 테이블, 현재 사용 안 함)
  - 실제로는 사용하지 않음
  - WebSocket에서 받은 메시지는 `messages` 테이블에 저장됨

---

## 4. 테스트 방법

### 1. Swagger UI

```
http://localhost:8001/docs
```

### 2. 메시지 전송 테스트

```bash
curl -X POST "http://localhost:8001/chat/send-message?user_id=123&project_id=1&content=테스트"
```

### 3. 메시지 조회 테스트

```bash
curl "http://localhost:8001/chat/projects/1/messages"
```

### 4. WebSocket 테스트

```javascript
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
ws.onmessage = (e) => console.log(JSON.parse(e.data));
```

---

## 5. 주의사항

### ⚠️ **중요한 점**

1. **테이블 이름**: `messages`를 사용 (소문자)
2. **Kafka 토픽**: `chat-messages` (실제 DB 저장용)
3. **WebSocket**: 실시간 통신만 담당, DB 저장은 chat-consumer가 처리
4. **프로젝트 ID**: 실제 DB의 `project_id` 값을 사용해야 함

### 📝 **프론트엔드 개발 시 주의**

- WebSocket 연결은 `project_id=1`이 실제 DB에 존재해야 함
- 메시지는 WebSocket으로 전송하면 자동으로 DB에 저장됨
- 이전 메시지는 REST API로 조회 가능

---

## 6. 환경 설정

### 로컬 개발

- DB: `15.134.72.103:8080` (서버 MySQL)
- Kafka: `localhost:9093` (로컬 Kafka)
- Redis: 연결 실패 (추후 인프라팀 협의 필요)

### 배포 환경

- DB: `infra_mysql:3306` (Jenkins Credentials)
- Kafka: `infra_kafka:9092` (Jenkins Credentials)
- Redis: `infra_redis:6379` (Jenkins Credentials)

---

**프론트엔드 연동 시 이 문서를 기준으로 개발하시면 됩니다!**
