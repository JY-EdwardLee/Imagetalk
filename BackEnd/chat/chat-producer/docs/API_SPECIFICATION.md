# 📚 PlayCon Chat API 명세서

**버전**: 1.0.0  
**기준일**: 2025-10-27  
**Base URL**: `http://localhost:8001`

---

## 목차

1. [채팅 API](#1-채팅-api)
2. [캔버스 API](#2-캔버스-api)
3. [WebSocket API](#3-websocket-api)
4. [데이터 모델](#4-데이터-모델)
5. [에러 코드](#5-에러-코드)

---

## 1. 채팅 API

### 1.1 채팅 메시지 조회

**엔드포인트**: `GET /chat/projects/{project_id}/messages`

**설명**: 채팅방의 이전 메시지를 조회합니다. 이미지 메시지는 `media` 정보가 포함됩니다.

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
      "is_updated": false,
      "created_at": "2025-10-27T08:00:00",
      "updated_at": null
    },
    {
      "message_id": 2,
      "sender_id": 456,
      "content": "디자인 완성했습니다",
      "message_type": "IMAGE",
      "is_updated": false,
      "created_at": "2025-10-27T09:00:00",
      "updated_at": null,
      "media": {
        "media_id": 101,
        "file_name": "design_v1.png",
        "file_url": "https://s3.../design_v1.png",
        "version": 1
      }
    }
  ],
  "count": 2
}
```

---

### 1.2 프로젝트 멤버 조회 (전체)

**엔드포인트**: `GET /chat/projects/{project_id}/members`

**설명**: 프로젝트에 등록된 모든 멤버를 조회합니다 (접속 여부 무관).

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
      "joined_at": "2025-10-27T08:00:00",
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
      "joined_at": "2025-10-27T09:00:00",
      "user_info": {
        "name": "김철수",
        "nickname": "chul-su",
        "profile_image": "https://...",
        "email": "kim@example.com"
      }
    }
  ],
  "member_count": 2
}
```

---

### 1.3 접속 중인 사용자 조회

**엔드포인트**: `GET /chat/projects/{project_id}/users`

**설명**: 현재 접속 중인 사용자 ID 목록만 조회합니다.

**파라미터**:

- `project_id` (path, required): 프로젝트 ID

**응답 예시**:

```json
{
  "project_id": 1,
  "users": ["123", "456"],
  "user_count": 2
}
```

---

### 1.4 사용자 정보 조회

**엔드포인트**: `GET /chat/users/{user_id}`

**설명**: 특정 사용자의 상세 정보를 조회합니다.

**파라미터**:

- `user_id` (path, required): 사용자 ID

**응답 예시**:

```json
{
  "status": "success",
  "user": {
    "user_id": 123,
    "email": "hong@example.com",
    "name": "홍길동",
    "nickname": "gil-dong",
    "profile_image": "https://...",
    "language": "ko",
    "social_provider": "google"
  }
}
```

---

## 2. 캔버스 API

### 2.1 프로젝트 이미지 목록 조회

**엔드포인트**: `GET /canvas/projects/{project_id}/media`

**설명**: Pitch-board의 모든 이미지를 조회합니다.

**파라미터**:

- `project_id` (path, required): 프로젝트 ID

**응답 예시**:

```json
[
  {
    "media_id": 103,
    "project_id": 1,
    "message_id": 5,
    "uploader_id": 123,
    "file_name": "design_v3.png",
    "file_url": "https://s3.../design_v3.png",
    "version": 1,
    "created_at": "2025-10-27T10:30:00"
  },
  {
    "media_id": 102,
    "project_id": 1,
    "message_id": 3,
    "uploader_id": 456,
    "file_name": "design_v2.png",
    "file_url": "https://s3.../design_v2.png",
    "version": 1,
    "created_at": "2025-10-27T09:15:00"
  }
]
```

---

### 2.2 캔버스 생성

**엔드포인트**: `POST /canvas/create`

**설명**: 이미지에 대한 피드백 캔버스를 생성합니다. 이미 캔버스가 존재하면 기존 캔버스를 반환합니다.

**파라미터**:

- `user_id` (query, required): 생성자 사용자 ID
- Request Body:
  ```json
  {
    "media_id": 101,
    "project_id": 1
  }
  ```

**응답 예시**:

```json
{
  "canvas_id": 1001,
  "media_id": 101,
  "project_id": 1,
  "created_by": 123,
  "created_at": "2025-10-27T10:00:00"
}
```

---

### 2.3 캔버스 정보 조회

**엔드포인트**: `GET /canvas/{canvas_id}`

**설명**: 캔버스 정보를 조회합니다.

**파라미터**:

- `canvas_id` (path, required): 캔버스 ID

**응답 예시**:

```json
{
  "canvas_id": 1001,
  "media_id": 101,
  "project_id": 1,
  "created_by": 123,
  "created_at": "2025-10-27T10:00:00"
}
```

---

### 2.4 레이어 목록 조회

**엔드포인트**: `GET /canvas/{canvas_id}/layers`

**설명**: 캔버스의 모든 레이어를 조회합니다.

**파라미터**:

- `canvas_id` (path, required): 캔버스 ID

**응답 예시**:

```json
[
  {
    "canvas_layer_id": 1,
    "canvas_id": 1001,
    "user_id": 123,
    "layer_name": "User 123",
    "is_visible": true,
    "created_at": "2025-10-27T10:00:00"
  },
  {
    "canvas_layer_id": 2,
    "canvas_id": 1001,
    "user_id": 456,
    "layer_name": "User 456",
    "is_visible": true,
    "created_at": "2025-10-27T10:01:00"
  }
]
```

---

### 2.5 레이어 객체 조회

**엔드포인트**: `GET /canvas/layers/{layer_id}/objects`

**설명**: 특정 레이어의 모든 객체를 조회합니다.

**파라미터**:

- `layer_id` (path, required): 레이어 ID

**응답 예시**:

```json
[
  {
    "canvas_layer_object_id": 1,
    "canvas_layer_id": 1,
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
    "created_at": "2025-10-27T10:02:00",
    "updated_at": "2025-10-27T10:02:00"
  },
  {
    "canvas_layer_object_id": 2,
    "canvas_layer_id": 1,
    "object_type": "RECTANGLE",
    "x": 100,
    "y": 100,
    "points": null,
    "fill": "#00FF00",
    "stroke": "#000000",
    "radius": null,
    "width": 150,
    "height": 100,
    "z_index": 1,
    "created_at": "2025-10-27T10:03:00",
    "updated_at": "2025-10-27T10:03:00"
  }
]
```

---

### 2.6 레이어 토글

**엔드포인트**: `PUT /canvas/layers/{layer_id}/toggle`

**설명**: 레이어의 표시/숨김 상태를 변경합니다.

**파라미터**:

- `layer_id` (path, required): 레이어 ID
- Request Body:
  ```json
  {
    "is_visible": false
  }
  ```

**응답 예시**:

```json
{
  "status": "success",
  "message": "레이어가 숨김 처리되었습니다.",
  "layer_id": 1,
  "is_visible": false
}
```

---

## 3. WebSocket API

### 3.1 채팅 WebSocket

**엔드포인트**: `WS /ws?user_id={user_id}&project_id={project_id}`

**설명**: 실시간 채팅을 위한 WebSocket 연결입니다.

**연결 예시**:

```javascript
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
```

**메시지 전송 형식**:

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

---

### 3.2 캔버스 WebSocket

**엔드포인트**: `WS /canvas/ws/{canvas_id}?user_id={user_id}`

**설명**: 실시간 이미지 피드백을 위한 WebSocket 연결입니다.

**연결 예시**:

```javascript
const ws = new WebSocket("ws://localhost:8001/canvas/ws/1001?user_id=123");
```

**이벤트 타입**:

#### 객체 생성

```json
{
  "type": "create_object",
  "object_data": {
    "object_type": "LINE",
    "x": 10,
    "y": 20,
    "stroke": "#FF0000"
  }
}
```

#### 객체 수정

```json
{
  "type": "update_object",
  "object_id": 123,
  "object_data": {
    "x": 30,
    "y": 40
  }
}
```

#### 객체 삭제

```json
{
  "type": "delete_object",
  "object_id": 123
}
```

#### 레이어 토글

```json
{
  "type": "toggle_layer",
  "layer_id": 5,
  "is_visible": false
}
```

**수신 메시지 타입**:

- `connection_established`: 연결 성공 (layer_id 포함)
- `object_created`: 객체 생성 알림
- `object_updated`: 객체 수정 알림
- `object_deleted`: 객체 삭제 알림
- `layer_toggled`: 레이어 토글 알림
- `user_joined_canvas`: 사용자 입장
- `user_left_canvas`: 사용자 퇴장
- `pong`: Ping 응답

---

## 4. 데이터 모델

### MessageType

- `TEXT`: 일반 텍스트 메시지
- `IMAGE`: 이미지 메시지
- `NOTICE`: 공지 메시지

### ObjectType

- `LINE`: 선
- `RECTANGLE`: 사각형
- `CIRCLE`: 원
- `PEN`: 자유 그리기

### MemberRole

- `OWNER`: 프로젝트 소유자
- `MEMBER`: 일반 멤버

---

## 5. 에러 코드

| 코드 | 설명                  |
| ---- | --------------------- |
| 400  | 잘못된 요청           |
| 404  | 리소스를 찾을 수 없음 |
| 500  | 서버 내부 오류        |

**에러 응답 예시**:

```json
{
  "detail": "캔버스를 찾을 수 없습니다"
}
```

---

## 📌 주의사항

1. **인증**: 현재 `user_id`는 쿼리 파라미터로 받습니다. 추후 JWT 인증으로 변경 예정입니다.
2. **Kafka**: 채팅 메시지는 Kafka를 통해 DB에 저장되지만, **캔버스 객체는 아직 미구현**입니다.
3. **이미지 업로드**: 이미지 업로드 API는 별도로 구현 예정입니다.

---
