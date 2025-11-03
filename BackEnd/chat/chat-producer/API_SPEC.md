**서버:** `http://localhost:8001`

**배포:** `https://dev.ssafy-playcon.co.kr`

**프로토콜:** `Socket.IO`

---

## ⚙️ 연결 정보

| 항목              | 설명                               |
| ----------------- | ---------------------------------- |
| **URL**           | `http://localhost:8001/socket.io/` |
| **필수 파라미터** | `user_id`, `project_id`            |
| **라이브러리**    | Socket.IO (v4.7.5 이상)            |

```jsx
const socket = io("http://localhost:8001", {
  path: "/socket.io/",
  transports: ["websocket", "polling"],
});
```

---

## 🧭 이벤트 구조 개요

| 구분            | 이벤트명             | 방향 | 설명                                       |
| --------------- | -------------------- | ---- | ------------------------------------------ |
| 🔹 연결         | `connect`            | C→S  | 서버 연결 시작                             |
| 🔹 입장         | `join_room`          | C→S  | 그룹 프로젝트 방 입장                      |
| 🔹 입장         | `join_direct_chat`   | C→S  | 1대1 채팅방 입장                           |
| 🔹 퇴장         | `leave_room`         | C→S  | 채팅방 퇴장                                |
| 💬 메시지       | `send_message`       | C→S  | 메시지 전송 (TEXT / IMAGE)                 |
| 📥 메시지       | `chat_message`       | S→C  | 메시지 수신 (전송자 제외)                  |
| 🖼 이미지        | `image_processing`   | S→C  | 이미지 업로드 중 알림                      |
| 🖼 이미지        | `image_complete`     | S→C  | 이미지 처리 완료 (전송자 포함 모든 사용자) |
| 🖼 이미지        | `image_error`        | S→C  | 이미지 처리 실패                           |
| 👋 사용자       | `user_joined`        | S→C  | 유저 입장 알림                             |
| 🚪 사용자       | `user_left`          | S→C  | 유저 퇴장 알림                             |
| 🤝 1:1 입장확인 | `joined_direct_chat` | S→C  | 1대1 채팅방 입장 완료                      |
| 🧩 캔버스       | `canvas_draw`        | C→S  | 실시간 캔버스 그리기 이벤트                |
| 🧩 캔버스       | `canvas_update`      | S→C  | 다른 사용자 캔버스 갱신 수신               |
| ⚠️ 오류         | `error`              | S→C  | 일반 오류 발생                             |

---

## 🧑‍🤝‍🧑 1️⃣ 그룹 프로젝트 채팅

### ✅ 방 입장

```jsx
socket.emit("join_room", {
  room: "1", // project_id
  user_info: { user_id: 1 },
});
```

---

## 💬 메시지 전송

### ✅ 텍스트 메시지 전송

```jsx
socket.emit("send_message", {
  room: "1", // project_id
  message_data: {
    content: "안녕하세요!",
    message_type: "TEXT",
    timestamp: new Date().toISOString(), // 선택적
  },
});
```

**응답 (`chat_message` 이벤트 - 전송자 제외):**

```json
{
  "content": "안녕하세요!",
  "message_type": "TEXT",
  "timestamp": "2025-11-03T13:40:15.782037",
  "user_info": {
    "user_id": 1,
    "name": "홍길동",
    "nickname": "길동이",
    "profile_image": "https://example.com/profile.jpg",
    "email": "hong@example.com"
  }
}
```

> ⚠️ **주의**: 전송한 사용자에게는 `chat_message` 이벤트가 전달되지 않습니다 (`skip_sid`). 전송자는 자신이 입력한 메시지를 즉시 UI에 표시해야 합니다.

---

### ✅ 이미지 메시지 전송

```jsx
socket.emit("send_message", {
  room: "1", // project_id
  message_data: {
    content: "data:image/png;base64,...", // base64 인코딩된 이미지
    file_name: "image.png",
    file_extension: "png",
    message_type: "IMAGE",
  },
});
```

**이미지 처리 흐름:**

1. **`image_processing` 이벤트** (모든 사용자)

   ```json
   {
     "message": "이미지 처리 중...",
     "timestamp": "2025-11-03T13:40:15.782037"
   }
   ```

   > 💡 이 시점에 로딩 스피너를 표시하세요.

2. **`image_complete` 이벤트** (전송자 포함 모든 사용자)

   ```json
   {
     "message": "이미지 처리 완료",
     "message_id": 89,
     "canvas_id": 15,
     "user_id": 1,
     "content": "a23844ad-f259-45a5-80d8-178a048b39f2.png", // 파일명만
     "message_type": "IMAGE",
     "user_info": {
       "user_id": 1,
       "name": "홍길동",
       "nickname": "길동이",
       "profile_image": "https://example.com/profile.jpg",
       "email": "hong@example.com"
     },
     "timestamp": "2025-11-03T13:40:16.123456"
   }
   ```

   > 💡 전송자는 이 이벤트로 로딩 스피너를 실제 이미지로 교체하세요.

3. **`chat_message` 이벤트** (전송자 제외, 다른 사용자)
   ```json
   {
     "message_id": 89,
     "user_id": 1,
     "content": "a23844ad-f259-45a5-80d8-178a048b39f2.png", // 파일명만
     "message_type": "IMAGE",
     "canvas_id": 15,
     "timestamp": "2025-11-03T13:40:16.123456",
     "user_info": {
       "user_id": 1,
       "name": "홍길동",
       "nickname": "길동이",
       "profile_image": "https://example.com/profile.jpg",
       "email": "hong@example.com"
     }
   }
   ```

**⚠️ 중요: 이미지 URL 구성**

- `content` 필드는 **파일명만** 저장됩니다 (예: `a23844ad-xxx.png`)
- 이미지 URL은 프론트엔드에서 다음과 같이 구성해야 합니다:

  ```javascript
  // 로컬 개발 환경
  const imageUrl = `http://localhost:8003/media/${data.user_id}/${data.content}`;

  // 배포 환경
  const imageUrl = `https://dev.ssafy-playcon.co.kr/media/${data.user_id}/${data.content}`;
  ```

- 예시: `http://localhost:8003/media/1/a23844ad-f259-45a5-80d8-178a048b39f2.png`

---

### ❌ 이미지 처리 실패

```json
{
  "message": "이미지 저장 실패", // 또는 구체적인 오류 메시지
  "timestamp": "2025-11-03T13:40:17.123456"
}
```

---

### ✅ 방 퇴장

```jsx
socket.emit("leave_room", { room: "1" });
```

---

## 💬 2️⃣ 1대1 채팅

### ✅ 채팅방 입장

```jsx
socket.emit("join_direct_chat", {
  user_id: 1, // 내 ID
  friend_id: 2, // 상대방 ID
});
```

### 📩 서버 응답

```json
{
  "type": "joined_direct_chat",
  "room": "direct_1_2",
  "friend_id": 2,
  "timestamp": "2025-11-03T13:40:15.782037"
}
```

### ✅ 메시지 전송 (1대1)

그룹 프로젝트 채팅과 동일합니다:

- 텍스트: `send_message` 이벤트 사용
- 이미지: `send_message` 이벤트 사용 (`message_type: "IMAGE"`)

---

## 📡 서버 → 클라이언트 이벤트 상세

### ✅ 텍스트 메시지 수신 (`chat_message`)

```json
{
  "content": "안녕하세요!",
  "message_type": "TEXT",
  "timestamp": "2025-11-03T13:40:15.782037",
  "user_info": {
    "user_id": 1,
    "name": "홍길동",
    "nickname": "길동이",
    "profile_image": "https://example.com/profile.jpg",
    "email": "hong@example.com"
  }
}
```

> ⚠️ 텍스트 메시지는 `message_id`가 포함되지 않습니다 (비동기 저장).

---

### ✅ 이미지 메시지 수신

**방법 1: `image_complete` 이벤트** (전송자 포함 모든 사용자)

```json
{
  "message": "이미지 처리 완료",
  "message_id": 89,
  "canvas_id": 15,
  "user_id": 1,
  "content": "a23844ad-f259-45a5-80d8-178a048b39f2.png",
  "message_type": "IMAGE",
  "user_info": {
    "user_id": 1,
    "name": "홍길동",
    "nickname": "길동이",
    "profile_image": "https://example.com/profile.jpg",
    "email": "hong@example.com"
  },
  "timestamp": "2025-11-03T13:40:16.123456"
}
```

**방법 2: `chat_message` 이벤트** (전송자 제외, 다른 사용자)

```json
{
  "message_id": 89,
  "user_id": 1,
  "content": "a23844ad-f259-45a5-80d8-178a048b39f2.png",
  "message_type": "IMAGE",
  "canvas_id": 15,
  "timestamp": "2025-11-03T13:40:16.123456",
  "user_info": {
    "user_id": 1,
    "name": "홍길동",
    "nickname": "길동이",
    "profile_image": "https://example.com/profile.jpg",
    "email": "hong@example.com"
  }
}
```

---

### 👋 사용자 입장 / 퇴장

```json
{
  "type": "user_joined",
  "user_id": 2,
  "message": "사용자 bob이 입장했습니다.",
  "timestamp": "2025-11-03T13:40:10.123456"
}
```

```json
{
  "type": "user_left",
  "user_id": 2,
  "message": "사용자 bob이 퇴장했습니다.",
  "timestamp": "2025-11-03T13:40:15.123456"
}
```

---

## 🎨 실시간 캔버스 협업

| 이벤트명        | 방향 | 설명                      |
| --------------- | ---- | ------------------------- |
| `canvas_draw`   | C→S  | 사용자 그리기 데이터 전송 |
| `canvas_update` | S→C  | 다른 사용자 변경사항 반영 |

### ✅ 그리기 전송

```jsx
socket.emit("canvas_draw", {
  room: "1", // project_id
  canvas_data: {
    object_type: "LINE",
    x: 10,
    y: 20,
    stroke: "#FF0000",
    user_id: 1,
  },
});
```

### ✅ 수신

```jsx
socket.on("canvas_update", (data) => {
  console.log("캔버스 업데이트:", data);
  // { object_type: 'LINE', x: 10, y: 20, stroke: '#FF0000', user_id: 2 }
});
```

---

## 🧾 이벤트 요약표

| 이벤트                      | 방향 | 설명                   | 비고                                        |
| --------------------------- | ---- | ---------------------- | ------------------------------------------- |
| `join_room`                 | C→S  | 그룹 프로젝트 입장     | `room`, `user_info`                         |
| `join_direct_chat`          | C→S  | 1대1 채팅 입장         | `user_id`, `friend_id`                      |
| `send_message`              | C→S  | 메시지 전송            | TEXT / IMAGE                                |
| `chat_message`              | S→C  | 새 메시지 수신         | 전송자 제외, `user_info` 포함               |
| `image_processing`          | S→C  | 이미지 처리 중         | 로딩 UI 표시                                |
| `image_complete`            | S→C  | 이미지 처리 완료       | 전송자 포함 모든 사용자, 이미지 데이터 포함 |
| `image_error`               | S→C  | 이미지 처리 실패       | 에러 알림                                   |
| `joined_direct_chat`        | S→C  | 1대1 입장 완료         | `room` 반환                                 |
| `user_joined` / `user_left` | S→C  | 유저 입퇴장 알림       | 실시간 표시                                 |
| `canvas_draw`               | C→S  | 캔버스 그리기 이벤트   | object 데이터 포함                          |
| `canvas_update`             | S→C  | 캔버스 실시간 업데이트 | 브로드캐스트                                |
| `error`                     | S→C  | 일반 오류              | 오류 메시지 포함                            |

---

## 🧠 프론트엔드 로직 예제

### 텍스트 메시지

```jsx
// 전송
socket.emit("send_message", {
  room: "1",
  message_data: {
    content: "안녕하세요!",
    message_type: "TEXT",
  },
});

// 수신 (다른 사용자들)
socket.on("chat_message", (data) => {
  if (data.message_type === "TEXT") {
    displayMessage(data.content, data.user_info);
  }
});
```

### 이미지 메시지

```jsx
// 전송
socket.emit("send_message", {
  room: "1",
  message_data: {
    content: base64Data,
    file_name: "image.png",
    file_extension: "png",
    message_type: "IMAGE",
  },
});

// 이미지 처리 중
socket.on("image_processing", () => {
  showLoadingSpinner();
});

// 이미지 처리 완료 (전송자 포함 모든 사용자)
socket.on("image_complete", (data) => {
  hideLoadingSpinner();
  const imageUrl = `http://localhost:8003/media/${data.user_id}/${data.content}`;
  displayImage(imageUrl, data.user_info, data.canvas_id);
});

// 다른 사용자 이미지 수신 (전송자 제외)
socket.on("chat_message", (data) => {
  if (data.message_type === "IMAGE") {
    const imageUrl = `http://localhost:8003/media/${data.user_id}/${data.content}`;
    displayImage(imageUrl, data.user_info, data.canvas_id);
  }
});

// 오류 처리
socket.on("image_error", (error) => {
  hideLoadingSpinner();
  showError(error.message);
});
```

---

## 🔍 주요 변경사항 (v2.0)

### 추가된 이벤트

- ✅ `image_complete`: 이미지 처리 완료 알림 (전송자 포함 모든 사용자)
  - 이미지 데이터 (`content`, `message_id`, `canvas_id`) 포함
  - 전송자가 로딩 스피너를 실제 이미지로 교체할 때 사용

### 변경된 필드

- ✅ 이미지 `content`: 절대 URL → **파일명만** 저장
  - 이전: `https://dev.ssafy-playcon.co.kr/media/1/image.png`
  - 현재: `a23844ad-f259-45a5-80d8-178a048b39f2.png`
  - URL은 프론트엔드에서 `http://localhost:8003/media/${user_id}/${content}` 형태로 구성

### 응답 형식

- ✅ 모든 메시지에 `user_info` 객체 항상 포함
  - `user_id`, `name`, `nickname`, `profile_image`, `email`
- ✅ 텍스트 메시지: `message_id` 없음 (비동기 저장)
- ✅ 이미지 메시지: `message_id`, `canvas_id` 포함

---

## 🖼️ 이미지 메시지 플로우 다이어그램

```
전송자                          서버                         다른 사용자
  |                              |                              |
  |-- send_message (IMAGE) ---->|                              |
  |                              |                              |
  |<-- image_processing ---------|------ image_processing ---->|
  |   [로딩 스피너 표시]          |     [로딩 스피너 표시]         |
  |                              |                              |
  |                              | [media-producer 호출]        |
  |                              | [DB 저장]                     |
  |                              |                              |
  |<-- image_complete -----------|------ image_complete ------->|
  |   [이미지 표시]                |     [이미지 표시]             |
  |                              |                              |
  |                              |------ chat_message --------->|
  |                              |     [이미지 표시]             |
```

---

## 📝 정리

| 구분                 | 용도                                | 주요 필드                                                 |
| -------------------- | ----------------------------------- | --------------------------------------------------------- |
| 🔹 **그룹 채팅**     | 여러 명이 참여하는 프로젝트 채팅    | `room: project_id`                                        |
| 🔹 **1대1 채팅**     | 친구 간 개인 대화                   | `room: direct_user1_user2`                                |
| 🖼 **이미지 메시지**  | media-producer 처리 → canvas 생성   | `content` (파일명), `canvas_id`, 프론트에서 URL 구성 필요 |
| 🎨 **실시간 캔버스** | 협업용 그림판                       | `canvas_draw`, `canvas_update`                            |
| ⚠️ **중요**          | 전송자는 `chat_message`를 받지 않음 | `image_complete` 또는 직접 UI 업데이트 필요               |
