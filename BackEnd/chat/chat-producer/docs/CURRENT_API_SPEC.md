# 📚 PlayCon Chat API 명세서 (최신 버전)

**버전**: 2.2.0  
**업데이트일**: 2025-10-29  
**Base URL**: `http://localhost:8001` (로컬), `https://dev.ssafy-playcon.co.kr` (배포)

---

## 📌 **현재 구현 상태**

### ✅ **완료된 기능**

- **Socket.IO 중심**: 모든 메시지가 Socket.IO로 처리
- **텍스트 메시지**: 즉시 브로드캐스트 + 비동기 DB 저장
- **이미지 메시지**: 동기 처리 (media-producer 호출, 캔버스 생성, DB 저장)
- **실시간 채팅**: Socket.IO 기반 양방향 통신
- **실시간 캔버스**: Socket.IO 기반 캔버스 그리기 및 협업
- **캔버스 API**: 미디어 파일 관리, 캔버스 생성, 레이어 관리
- **Kafka**: 메시지 큐잉 및 이벤트 처리
- **DB 저장**: messages 테이블에 저장 (실제 DB 테이블명)

### 🔧 **인증 방식**

- **JWT 인증 제거**: 개발 속도 향상을 위해 JWT 인증을 제거
- **직접 user_id 전달**: 프론트엔드에서 쿼리 파라미터로 `user_id` 직접 전달

---

## 1. 채팅 API (`/chat`)

### 1.1 프로젝트 목록 조회

**엔드포인트**: `GET /chat/projects/{user_id}`

**설명**: 사용자가 속한 모든 프로젝트(채팅방) 목록을 조회합니다. 프론트엔드에서 user_id를 경로 파라미터로 직접 전달합니다.

**인증**: 없음 (개발 속도 향상을 위해 JWT 인증 제거)

**파라미터**:

- `user_id` (path, required): 사용자 ID

**요청 예시**:

```
GET /chat/projects/1
```

**응답 예시**:

```json
{
  "status": "success",
  "user_id": 4,
  "projects": [
    {
      "project_id": 1,
      "project_name": "프로젝트 A",
      "project_description": "설명",
      "chat_type": "group", // 채팅방 타입 (group: 단체, direct: 1대1)
      "is_private": false,
      "max_members": 10,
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
      "unread_count": 0,
      "joined_at": "2025-01-28T09:00:00"
    }
  ],
  "total_count": 1
}
```

**응답 필드 설명**:

- `project_id`: 프로젝트(채팅방) ID
- `project_name`: 프로젝트 이름
- `project_description`: 프로젝트 설명
- `chat_type`: 채팅방 타입 (`group`: 단체 프로젝트, `direct`: 1대1 채팅)
- `is_private`: 비공개 여부 (`true`: 1대1 채팅, `false`: 단체 프로젝트)
- `max_members`: 최대 멤버 수
- `owner_id`: 프로젝트 소유자 ID
- `member_count`: 현재 멤버 수
- `last_message`: 최근 메시지 정보 (없으면 `null`)
- `has_image`: 최근 메시지가 이미지인지 여부
- `unread_count`: 읽지 않은 메시지 개수 (현재는 0으로 고정)
- `joined_at`: 사용자가 프로젝트에 참여한 시간

**정렬**: 최근 메시지 시간순으로 내림차순 정렬

**테이블**: `project_members`, `projects`, `messages`

---

### 1.2 채팅 메시지 조회

**엔드포인트**: `GET /chat/projects/{project_id}/messages`

**설명**: 특정 프로젝트의 모든 채팅 메시지를 조회합니다. **실제 DB의 `messages` 테이블에서 조회**합니다.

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
      "content": "https://dev.ssafy-playcon.co.kr/media/123/image_20251028_132500.png",
      "message_type": "IMAGE",
      "canvas_id": 456,
      "is_updated": false,
      "created_at": "2025-10-28T13:25:00",
      "updated_at": null,
      "media": {
        "media_id": 789,
        "file_name": "image_20251028_132500.png",
        "file_url": "https://dev.ssafy-playcon.co.kr/media/123/image_20251028_132500.png",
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
  - **텍스트 메시지**: 실제 텍스트 내용
  - **이미지 메시지**: EC2에서 생성된 실제 이미지 URL (예: `https://dev.ssafy-playcon.co.kr/media/123/image.png`)
- `message_type`: 메시지 타입 (`TEXT`, `IMAGE`, `NOTICE`)
- `canvas_id`: 캔버스 ID (이미지 메시지인 경우, 텍스트 메시지는 `null`)
- `is_updated`: 메시지 수정 여부
- `created_at`: 생성 시간
- `updated_at`: 수정 시간
- `media`: 이미지 메시지인 경우 미디어 파일 상세 정보 (선택적)
  - `media_id`: 미디어 파일 ID
  - `file_name`: 원본 파일명
  - `file_url`: 실제 이미지 URL
  - `version`: 파일 버전

**프론트엔드 구분 로직**:

```javascript
// 텍스트 메시지
if (message.message_type === "TEXT" && message.canvas_id === null) {
  // 텍스트 메시지 표시
  displayTextMessage(message.content);
}

// 이미지 메시지 (캔버스 페이지 이동 가능)
if (message.message_type === "IMAGE" && message.canvas_id !== null) {
  // 이미지 표시 (content에 실제 이미지 URL이 있음)
  displayImageMessage(message.content); // https://dev.ssafy-playcon.co.kr/media/123/image.png

  // 이미지 클릭 시 캔버스 페이지로 이동
  imageElement.onclick = () => {
    window.location.href = `/canvas/${message.canvas_id}`;
  };
}
```

**테이블**: `messages`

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
      "joined_at": "2025-10-28T13:00:00",
      "user_info": {
        "name": "Alice",
        "nickname": "alice",
        "profile_image": "http://example.com/alice.jpg",
        "email": "alice@example.com"
      }
    },
    {
      "user_id": 456,
      "role": "MEMBER",
      "joined_at": "2025-10-28T13:05:00",
      "user_info": {
        "name": "Bob",
        "nickname": "bob",
        "profile_image": "http://example.com/bob.jpg",
        "email": "bob@example.com"
      }
    }
  ],
  "member_count": 2
}
```

**테이블**: `project_members`, `users`

---

### 1.4 친구 목록 조회

**엔드포인트**: `GET /chat/friends`

**설명**: 사용자의 친구 목록을 조회합니다.

**인증**: 없음 (user_id 직접 전달)

**파라미터**:

- `user_id` (query, required): 사용자 ID

**요청 예시**:

```
GET /chat/friends?user_id=1
```

**응답 예시**:

```json
{
  "status": "success",
  "friends": [
    {
      "user_id": 2,
      "name": "Bob",
      "nickname": "bob",
      "profile_image": "https://example.com/bob.jpg"
    },
    {
      "user_id": 3,
      "name": "Carol",
      "nickname": "carol",
      "profile_image": "https://example.com/carol.jpg"
    }
  ],
  "count": 2
}
```

**응답 필드 설명**:

- `user_id`: 친구의 사용자 ID
- `name`: 친구의 실제 이름
- `nickname`: 친구의 닉네임
- `profile_image`: 친구의 프로필 이미지 URL

**테이블**: `friends`, `users`

---

### 1.5 1대1 채팅방 생성

**엔드포인트**: `POST /chat/direct-chat`

**설명**: 친구와의 1대1 채팅방을 생성합니다. 기존 채팅방이 있으면 기존 채팅방을 반환합니다.

**인증**: 없음 (user_id 직접 전달)

**파라미터**:

- `friend_id` (body, required): 친구 ID
- `user_id` (query, required): 현재 사용자 ID

**요청 예시**:

```
POST /chat/direct-chat?user_id=1
Content-Type: application/json

{
  "friend_id": 2
}
```

**응답 예시**:

```json
{
  "status": "success",
  "project_id": 2,
  "name": "Alice & Bob",
  "is_existing": false
}
```

**응답 필드 설명**:

- `project_id`: 생성된 또는 기존 프로젝트 ID
- `name`: 채팅방 이름 (사용자 이름 조합)
- `is_existing`: 기존 채팅방인지 여부

**에러 응답**:

```json
{
  "detail": "친구 관계가 아닙니다."
}
```

**테이블**: `friends`, `projects`, `project_members`, `users`

---

### 1.6 사용자 정보 조회

**엔드포인트**: `GET /chat/users/{user_id}`

**설명**: 특정 사용자의 기본 정보를 조회합니다.

**파라미터**:

- `user_id` (path, required): 사용자 ID

**응답 예시**:

```json
{
  "status": "success",
  "user": {
    "user_id": 123,
    "name": "Alice",
    "nickname": "alice",
    "profile_image": "http://example.com/alice.jpg",
    "email": "alice@example.com"
  }
}
```

**테이블**: `users`

---

## 2. 캔버스 API (`/canvas`)

### 2.1 미디어 파일 조회 (프로젝트별)

**엔드포인트**: `GET /canvas/projects/{project_id}/media`

**설명**: 특정 프로젝트에 업로드된 모든 미디어 파일 목록을 조회합니다.

**파라미터**:

- `project_id` (path, required): 프로젝트 ID

**응답 예시**:

```json
{
  "status": "success",
  "project_id": 1,
  "media_files": [
    {
      "media_id": 1,
      "file_name": "image1.png",
      "file_url": "http://example.com/image1.png",
      "uploader_id": 123,
      "version": 1,
      "created_at": "2025-10-28T10:00:00"
    }
  ],
  "count": 1
}
```

**테이블**: `media_files`

---

### 2.2 특정 미디어 파일 조회

**엔드포인트**: `GET /canvas/media/{media_id}`

**설명**: 특정 미디어 파일의 상세 정보를 조회합니다.

**파라미터**:

- `media_id` (path, required): 미디어 파일 ID

**응답 예시**:

```json
{
  "status": "success",
  "media_file": {
    "media_id": 1,
    "project_id": 1,
    "message_id": 101,
    "uploader_id": 123,
    "file_name": "image1.png",
    "file_url": "http://example.com/image1.png",
    "version": 1,
    "created_at": "2025-10-28T10:00:00"
  }
}
```

**테이블**: `media_files`

---

### 2.3 캔버스 방 생성

**엔드포인트**: `POST /canvas/create`

**설명**: 새로운 캔버스 방을 생성합니다. (이미지 메시지 업로드 시 자동 생성)

**요청 바디**:

```json
{
  "media_id": 1,
  "project_id": 1,
  "creator_id": 123,
  "title": "새로운 캔버스"
}
```

**응답 예시**:

```json
{
  "status": "success",
  "message": "캔버스 방 생성 완료",
  "canvas_id": 1
}
```

**테이블**: `canvas_rooms`

---

### 2.4 캔버스 방 정보 조회

**엔드포인트**: `GET /canvas/{canvas_id}`

**설명**: 특정 캔버스 방의 상세 정보를 조회합니다.

**파라미터**:

- `canvas_id` (path, required): 캔버스 ID

**응답 예시**:

```json
{
  "status": "success",
  "canvas_room": {
    "canvas_id": 1,
    "media_id": 1,
    "creator_id": 123,
    "project_id": 1,
    "title": "새로운 캔버스",
    "is_active": true,
    "created_at": "2025-10-28T10:00:00",
    "media_file": {
      "media_id": 1,
      "file_url": "http://example.com/image1.png"
    }
  }
}
```

**테이블**: `canvas_rooms`, `media_files`

---

### 2.5 캔버스 레이어 목록 조회

**엔드포인트**: `GET /canvas/{canvas_id}/layers`

**설명**: 특정 캔버스 방의 모든 레이어 목록을 조회합니다.

**파라미터**:

- `canvas_id` (path, required): 캔버스 ID

**응답 예시**:

```json
{
  "status": "success",
  "canvas_id": 1,
  "layers": [
    {
      "canvas_layer_id": 1,
      "user_id": 123,
      "layer_name": "Alice's Layer",
      "is_visible": true,
      "created_at": "2025-10-28T10:05:00"
    }
  ],
  "count": 1
}
```

**테이블**: `canvas_layers`

---

### 2.6 레이어 객체 목록 조회

**엔드포인트**: `GET /canvas/layers/{layer_id}/objects`

**설명**: 특정 레이어에 속한 모든 객체 목록을 조회합니다.

**파라미터**:

- `layer_id` (path, required): 레이어 ID

**응답 예시**:

```json
{
  "status": "success",
  "canvas_layer_id": 1,
  "objects": [
    {
      "canvas_layer_object_id": 1,
      "object_type": "LINE",
      "x": 10,
      "y": 20,
      "points": null,
      "fill": null,
      "stroke": "#FF0000",
      "radius": null,
      "width": null,
      "height": null,
      "z_index": 0,
      "created_at": "2025-10-28T10:10:00",
      "updated_at": "2025-10-28T10:10:00"
    }
  ],
  "count": 1
}
```

**테이블**: `canvas_layer_objects`

---

### 2.7 레이어 가시성 토글

**엔드포인트**: `PUT /canvas/layers/{layer_id}/toggle`

**설명**: 특정 레이어의 가시성(`is_visible`)을 토글합니다.

**파라미터**:

- `layer_id` (path, required): 레이어 ID

**응답 예시**:

```json
{
  "status": "success",
  "message": "레이어 가시성 토글 완료",
  "canvas_layer_id": 1,
  "is_visible": false
}
```

**테이블**: `canvas_layers`

---

## 3. Socket.IO API

### 3.1 실시간 채팅

**엔드포인트**: `Socket.IO /socket.io/`

**설명**: 실시간 채팅을 위한 Socket.IO 연결입니다.

**연결 URL**:

```
http://localhost:8001/socket.io/
```

**클라이언트 연결**:

```javascript
const socket = io("http://localhost:8001");
```

**필수 Query 파라미터**:

| 파라미터   | 설명                |
| ---------- | ------------------- |
| user_id    | 사용자 ID           |
| project_id | 채팅방(프로젝트) ID |

## 💬 채팅 이벤트

### 1️⃣ 클라이언트 → 서버

| 이벤트명           | 설명                        |
| ------------------ | --------------------------- |
| `join_room`        | 채팅방 입장 (단체 프로젝트) |
| `join_direct_chat` | 1대1 채팅방 입장            |
| `leave_room`       | 채팅방 퇴장                 |
| `send_message`     | 메시지 전송 (TEXT / IMAGE)  |

### ✅ 예시: 단체 프로젝트 방 입장

```javascript
socket.emit("join_room", {
  room: "1", // project_id
  user_info: { user_id: 1, name: "Alice" },
});
```

### ✅ 예시: 1대1 채팅방 입장

```javascript
socket.emit("join_direct_chat", {
  user_id: 1, // 현재 사용자 ID
  friend_id: 2, // 친구 ID
  name: "Alice", // 사용자 이름
});
```

### ✅ 예시: 텍스트 메시지 전송

```javascript
socket.emit("send_message", {
  room: "1",
  message_data: {
    user_id: 1,
    message_type: "TEXT",
    content: "안녕하세요!",
    timestamp: new Date().toISOString(),
  },
});
```

### ✅ 예시: 이미지 메시지 전송

```javascript
socket.emit("send_message", {
  room: "1",
  message_data: {
    user_id: 1,
    message_type: "IMAGE",
    content: "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...", // base64
    file_name: "image.png",
    file_extension: "png",
    timestamp: new Date().toISOString(),
  },
});
```

### ✅ 예시: 방 퇴장

```javascript
socket.emit("leave_room", { room: "1" });
```

---

### 2️⃣ 서버 → 클라이언트

| 이벤트명             | 설명                                   |
| -------------------- | -------------------------------------- |
| `user_joined`        | 사용자가 방에 입장함                   |
| `user_left`          | 사용자가 방을 나감                     |
| `room_users`         | 현재 방의 접속자 목록                  |
| `chat_message`       | 새 메시지 수신 (TEXT / IMAGE / NOTICE) |
| `image_processing`   | 이미지 처리 중 상태 알림               |
| `image_error`        | 이미지 처리 실패 알림                  |
| `joined_direct_chat` | 1대1 채팅방 입장 확인                  |

---

### 📩 응답 예시

### ✅ (1) 연결 성공

```json
{
  "type": "connection_established",
  "message": "채팅 서버에 연결되었습니다.",
  "user_id": 1,
  "project_id": 1,
  "timestamp": "2025-10-29T14:30:00Z"
}
```

### ✅ (2) 텍스트 메시지 수신

```json
{
  "type": "message",
  "user_id": 1,
  "room_id": "1",
  "content": "안녕하세요!",
  "message_type": "TEXT",
  "canvas_id": null,
  "message_id": 101,
  "timestamp": "2025-10-29T14:30:02Z",
  "user_info": {
    "user_id": 1,
    "name": "Alice",
    "nickname": "alice",
    "profile_image": "https://example.com/alice.jpg",
    "email": "alice@example.com"
  }
}
```

### ✅ (3) 이미지 처리 중

```json
{
  "type": "image_processing",
  "message": "이미지 업로드 중...",
  "timestamp": "2025-10-29T14:30:05Z"
}
```

### ✅ (4) 이미지 처리 완료 (프론트가 보여줄 최종 응답)

```json
{
  "type": "message",
  "user_id": 1,
  "room_id": "1",
  "content": "https://dev.ssafy-playcon.co.kr/media/1/image_20251029_143006.png",
  "message_type": "IMAGE",
  "canvas_id": 1,
  "message_id": 102,
  "timestamp": "2025-10-29T14:30:06Z",
  "user_info": {
    "user_id": 1,
    "name": "Alice",
    "nickname": "alice",
    "profile_image": "https://example.com/alice.jpg",
    "email": "alice@example.com"
  }
}
```

> 🖼️ content 필드에 업로드된 이미지의 URL이 담겨옵니다.
>
> 이 URL을 그대로 `<img src="...">`로 표시하면 됩니다.

### ❌ (5) 이미지 처리 실패

```json
{
  "type": "error",
  "message": "이미지 처리 실패: 파일 용량 초과",
  "timestamp": "2025-10-29T14:30:07Z"
}
```

### 👋 (6) 사용자 입장

```json
{
  "type": "user_joined",
  "user_id": 2,
  "message": "사용자 bob이 입장했습니다.",
  "timestamp": "2025-10-29T14:30:10Z"
}
```

### 🚪 (7) 사용자 퇴장

```json
{
  "type": "user_left",
  "user_id": 2,
  "message": "사용자 bob이 퇴장했습니다.",
  "timestamp": "2025-10-29T14:35:00Z"
}
```

### 💬 (8) 1대1 채팅방 입장 확인

```json
{
  "type": "joined_direct_chat",
  "room": "direct_1_2",
  "friend_id": 2,
  "timestamp": "2025-10-29T14:30:15Z"
}
```

## 🧾 이벤트 요약표

| 이벤트               | 방향              | 설명                  | 필수 파라미터                  |
| -------------------- | ----------------- | --------------------- | ------------------------------ |
| `join_room`          | 클라이언트 → 서버 | 단체 프로젝트 방 입장 | `room`, `user_info`            |
| `join_direct_chat`   | 클라이언트 → 서버 | 1대1 채팅방 입장      | `user_id`, `friend_id`, `name` |
| `leave_room`         | 클라이언트 → 서버 | 방 퇴장               | `room`                         |
| `send_message`       | 클라이언트 → 서버 | 메시지 전송           | `room`, `message_data`         |
| `user_joined`        | 서버 → 클라이언트 | 사용자 입장 알림      | -                              |
| `user_left`          | 서버 → 클라이언트 | 사용자 퇴장 알림      | -                              |
| `chat_message`       | 서버 → 클라이언트 | 새 메시지 수신        | -                              |
| `image_processing`   | 서버 → 클라이언트 | 이미지 처리 중        | -                              |
| `image_error`        | 서버 → 클라이언트 | 이미지 처리 실패      | -                              |
| `joined_direct_chat` | 서버 → 클라이언트 | 1대1 채팅방 입장 확인 | -                              |
| `room_users`         | 서버 → 클라이언트 | 방 사용자 목록        | -                              |

---

### 3.2 실시간 캔버스 협업

**설명**: 실시간 캔버스 그리기 및 협업을 위한 Socket.IO 이벤트입니다.

**이벤트 형식**:

**클라이언트 → 서버**:

```javascript
// 캔버스 그리기 이벤트 (프로젝트 1번에서 캔버스에 그리기)
socket.emit("canvas_draw", {
  room: "1", // project_id (프로젝트 ID)
  canvas_data: {
    object_type: "LINE", // 객체 타입 (LINE, RECTANGLE, CIRCLE, PEN)
    x: 10, // X 좌표
    y: 20, // Y 좌표
    stroke: "#FF0000", // 선 색상
    user_id: 1, // 그린 사용자 ID
  },
});
```

**서버 → 클라이언트**:

```javascript
// 캔버스 업데이트 수신 (다른 사용자가 캔버스에 그렸을 때)
socket.on("canvas_update", (data) => {
  console.log("캔버스 업데이트:", data);
  // {
  //   object_type: 'LINE',       // 객체 타입
  //   x: 10,                     // X 좌표
  //   y: 20,                     // Y 좌표
  //   stroke: '#FF0000',         // 선 색상
  //   user_id: 2                 // 그린 사용자 ID
  // }
});
```

**이벤트 타입**:

- `canvas_draw`: 캔버스 그리기 이벤트 전송
- `canvas_update`: 캔버스 업데이트 수신

---

## 4. 에러 응답

### 4.1 공통 에러 형식

```json
{
  "detail": "에러 메시지"
}
```

### 4.2 HTTP 상태 코드

- `200`: 성공
- `400`: 잘못된 요청
- `401`: 인증 실패 (JWT 토큰 없음 또는 유효하지 않음)
- `404`: 리소스를 찾을 수 없음
- `500`: 서버 내부 오류

### 4.3 인증 에러 예시

```json
{
  "detail": "Authorization 헤더가 필요합니다"
}
```

```json
{
  "detail": "토큰이 만료되었습니다"
}
```

---

## 5. 데이터베이스 스키마

### 5.1 주요 테이블

- `messages`: 채팅 메시지
- `projects`: 프로젝트 정보 (채팅방 + 1대1 채팅방)
- `project_members`: 프로젝트 멤버
- `users`: 사용자 정보
- `friends`: 친구 관계
- `media_files`: 미디어 파일
- `canvas_rooms`: 캔버스 방
- `canvas_layers`: 캔버스 레이어
- `canvas_layer_objects`: 캔버스 레이어 객체

### 5.2 메시지 타입

- `TEXT`: 텍스트 메시지
- `IMAGE`: 이미지 메시지 (캔버스 연결됨)
- `NOTICE`: 시스템 알림

---

## 6. 개발 가이드

### 6.1 Swagger UI 접속

```
http://localhost:8001/docs
```

### 6.2 JWT 토큰 설정

Swagger UI에서 "Authorize" 버튼 클릭 후:

```
Bearer <your-jwt-token>
```

### 6.3 Socket.IO 테스트

Socket.IO는 Swagger UI에서 직접 테스트할 수 없으므로 별도 도구 사용:

- 브라우저 개발자 도구
- Socket.IO 클라이언트 라이브러리
- Postman (Socket.IO 지원)

### 6.4 프론트엔드 연동 예시

```javascript
// Socket.IO 클라이언트 로드
const script = document.createElement("script");
script.src = "https://cdn.socket.io/4.7.5/socket.io.min.js";
document.head.appendChild(script);

// Socket.IO 연결
const socket = io("http://localhost:8001");

// 연결 이벤트
socket.on("connect", () => {
  console.log("Socket.IO 연결 성공!");

  // 단체 프로젝트 채팅방에 입장
  socket.emit("join_room", {
    room: "1", // project_id
    user_info: { user_id: 1, name: "Alice" },
  });

  // 또는 1대1 채팅방에 입장
  socket.emit("join_direct_chat", {
    user_id: 1, // 현재 사용자 ID
    friend_id: 2, // 친구 ID
    name: "Alice", // 사용자 이름
  });
});

// 메시지 수신
socket.on("chat_message", (data) => {
  console.log("새 메시지:", data);

  // 텍스트 메시지
  if (data.message_type === "TEXT") {
    displayTextMessage(data);
    // 사용자 정보 활용
    console.log(`발신자: ${data.user_info.name} (${data.user_info.nickname})`);
    console.log(`프로필 이미지: ${data.user_info.profile_image}`);
  }

  // 이미지 메시지
  if (data.message_type === "IMAGE") {
    displayImageMessage(data);
    // 사용자 정보 활용
    console.log(`발신자: ${data.user_info.name} (${data.user_info.nickname})`);
    console.log(`프로필 이미지: ${data.user_info.profile_image}`);

    // 이미지 클릭 시 캔버스 페이지로 이동
    imageElement.onclick = () => {
      window.location.href = `/canvas/${data.canvas_id}`;
    };
  }
});

// 사용자 입장/퇴장
socket.on("user_joined", (data) => {
  console.log("사용자 입장:", data);
  showNotification(`${data.user_id}님이 입장했습니다.`);
});

socket.on("user_left", (data) => {
  console.log("사용자 퇴장:", data);
  showNotification(`${data.user_id}님이 퇴장했습니다.`);
});

// 1대1 채팅방 입장 확인
socket.on("joined_direct_chat", (data) => {
  console.log("1대1 채팅방 입장:", data);
  // { room: 'direct_1_2', friend_id: 2 }
});

// 이미지 처리 상태
socket.on("image_processing", (data) => {
  console.log("이미지 처리 중:", data);
  showLoadingMessage("이미지 업로드 중...");
});

socket.on("image_error", (data) => {
  console.log("이미지 처리 실패:", data);
  showErrorMessage(data.message);
});

// 메시지 전송 함수
function sendTextMessage(content) {
  socket.emit("send_message", {
    room: "1", // project_id
    message_data: {
      user_id: 1,
      message_type: "TEXT",
      content: content,
      timestamp: new Date().toISOString(),
    },
  });
}

// 이미지 전송 함수
function sendImageMessage(base64Data, fileName, fileExtension) {
  socket.emit("send_message", {
    room: "1", // project_id
    message_data: {
      user_id: 1,
      message_type: "IMAGE",
      content: base64Data,
      file_name: fileName,
      file_extension: fileExtension,
      timestamp: new Date().toISOString(),
    },
  });
}

// 캔버스 그리기 (프로젝트 1번에서 캔버스에 그리기)
function drawOnCanvas(objectData) {
  socket.emit("canvas_draw", {
    room: "1", // project_id
    canvas_data: {
      ...objectData, // 그리기 데이터 (x, y, stroke 등)
      user_id: 1, // 그린 사용자 ID
    },
  });
}

// 캔버스 업데이트 수신 (다른 사용자가 캔버스에 그렸을 때)
socket.on("canvas_update", (data) => {
  console.log("캔버스 업데이트:", data);
  updateCanvas(data);
});
```

---

## 7. 변경 사항 (v2.0.0)

### 7.1 제거된 API

- ~~`GET /chat/chatrooms`~~ - 하위 호환성용 (제거됨)
- ~~`POST /chat/send-message`~~ - REST API 방식 (WebSocket으로 대체)
- ~~`POST /chat/upload-image`~~ - REST API 방식 (WebSocket으로 대체)

### 7.2 변경된 API

- `GET /chat/projects/{user_id}` - JWT 인증 제거, user_id 직접 전달
- 프로젝트 목록 응답에 `chat_type` 필드 추가

### 7.3 추가된 기능

- **Socket.IO 중심 설계**: 모든 메시지가 Socket.IO로 처리
- **텍스트 메시지**: 즉시 브로드캐스트 + 비동기 DB 저장 (Redis + MySQL)
- **이미지 메시지**: 동기 처리 (Base64 → media-producer → 캔버스 생성)
- **실시간 피드백**: 이미지 처리 중 로딩 메시지
- **완전한 캔버스 API**: 미디어 파일 관리, 캔버스 생성, 레이어 관리
- **실시간 캔버스 협업**: Socket.IO 기반 캔버스 그리기 및 협업
- **방 기반 통신**: 프로젝트별 방(Room) 관리 (`room: '1'` = `project_id = 1`)
- **사용자 관리**: 실시간 사용자 입장/퇴장 알림
- **직관적 Room ID**: `room: '1'` 방식으로 프로젝트 ID와 직접 매핑
- **1대1 채팅**: 친구와의 개인 채팅 기능
- **친구 관리**: 친구 목록 조회 및 1대1 채팅방 생성
- **채팅방 타입 구분**: `is_private` 필드로 1대1/단체 채팅방 구분
- **명세서 개선**: 프론트엔드 친화적인 명확한 API 문서
- **메시지 사용자 정보**: 실시간 메시지에 발신자 닉네임, 프로필 이미지 포함

---

**문서 작성자**: Backend Team  
**최종 업데이트**: 2025-10-29  
**문서 버전**: 2.1.0
