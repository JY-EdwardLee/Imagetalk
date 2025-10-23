# 채팅 서비스 API 명세서 (실제 DB 스키마 기반)

## 📋 서비스 개요

- **서비스명**: Chat Service (Project-based)
- **포트**: 8001
- **기본 URL**: `http://localhost:8001`
- **WebSocket URL**: `ws://localhost:8001/ws`
- **담당자**: [당신의 이름]
- **데이터베이스**: MySQL + Redis
- **메시지 브로커**: Apache Kafka

## 🔗 API 엔드포인트

### 1. 서비스 상태 확인

#### GET `/`

서비스 기본 정보 조회

**요청:**

```http
GET http://localhost:8001/
```

**응답:**

```json
{
  "service": "Chat Service (Project-based)",
  "status": "running",
  "port": 8001,
  "active_connections": 2,
  "active_projects": 1,
  "kafka_topics": ["chat-messages", "user-events", "system-events"]
}
```

### 2. 헬스 체크

#### GET `/health`

서비스 상태 및 연결 정보 조회

**요청:**

```http
GET http://localhost:8001/health
```

**응답:**

```json
{
  "status": "healthy",
  "service": "chat",
  "active_connections": 2,
  "active_rooms": 1,
  "rooms": ["general", "room1"]
}
```

### 3. 채팅방 목록 조회

#### GET `/api/chat/rooms`

활성 채팅방 목록 조회

**요청:**

```http
GET http://localhost:8001/api/chat/rooms
```

**응답:**

```json
{
  "rooms": {
    "general": {
      "id": "general",
      "user_count": 2,
      "users": ["userA", "userB"]
    },
    "room1": {
      "id": "room1",
      "user_count": 1,
      "users": ["userC"]
    }
  },
  "total_rooms": 2
}
```

### 4. 채팅방 사용자 목록 조회

#### GET `/api/chat/rooms/{room_id}/users`

특정 채팅방의 사용자 목록 조회

**요청:**

```http
GET http://localhost:8001/api/chat/rooms/general/users
```

**응답:**

```json
{
  "room_id": "general",
  "users": ["userA", "userB"],
  "user_count": 2
}
```

## 🔌 WebSocket 연결

### 연결 URL

```
ws://localhost:8001/ws?user_id={user_id}&room_id={room_id}
```

**파라미터:**

- `user_id`: 사용자 ID (필수)
- `room_id`: 채팅방 ID (선택, 기본값: "general")

**예시:**

```
ws://localhost:8001/ws?user_id=user123&room_id=general
```

### WebSocket 메시지 형식

#### 1. 클라이언트 → 서버 (전송)

**일반 메시지:**

```json
{
  "type": "message",
  "content": "안녕하세요!"
}
```

**연결 상태 확인:**

```json
{
  "type": "ping"
}
```

#### 2. 서버 → 클라이언트 (수신)

**연결 성공:**

```json
{
  "type": "connection_established",
  "message": "채팅 서버에 연결되었습니다.",
  "user_id": "user123",
  "room_id": "general",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

**사용자 입장 알림:**

```json
{
  "type": "user_joined",
  "user_id": "user456",
  "message": "user456님이 입장했습니다.",
  "timestamp": "2024-01-15T10:30:15.000Z"
}
```

**사용자 퇴장 알림:**

```json
{
  "type": "user_left",
  "user_id": "user456",
  "message": "user456님이 퇴장했습니다.",
  "timestamp": "2024-01-15T10:35:00.000Z"
}
```

**채팅 메시지:**

```json
{
  "type": "message",
  "sender_id": 123,
  "project_id": 456,
  "content": "안녕하세요!",
  "message_type": "TEXT",
  "reply_to": null,
  "timestamp": "2024-01-15T10:30:30.000Z"
}
```

**채팅방 사용자 목록:**

```json
{
  "type": "room_users",
  "room_id": "general",
  "users": ["user123", "user456"],
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

**연결 상태 응답:**

```json
{
  "type": "pong",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

## 🚀 프론트엔드 구현 예시

### React 컴포넌트 예시

```jsx
import React, { useState, useEffect } from "react";

function ChatComponent() {
  const [ws, setWs] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState("");
  const [isConnected, setIsConnected] = useState(false);
  const [roomUsers, setRoomUsers] = useState([]);

  // WebSocket 연결
  useEffect(() => {
    const websocket = new WebSocket(
      "ws://localhost:8001/ws?user_id=user123&room_id=general"
    );

    websocket.onopen = () => {
      console.log("✅ 웹소켓 연결 성공");
      setIsConnected(true);
    };

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log("📨 받은 메시지:", data);

      switch (data.type) {
        case "connection_established":
          console.log("연결 성공:", data.message);
          break;

        case "user_joined":
          console.log("사용자 입장:", data.user_id);
          break;

        case "user_left":
          console.log("사용자 퇴장:", data.user_id);
          break;

        case "message":
          setMessages((prev) => [...prev, data]);
          break;

        case "room_users":
          setRoomUsers(data.users);
          break;

        case "pong":
          console.log("연결 상태 확인됨");
          break;
      }
    };

    websocket.onclose = () => {
      console.log("❌ 웹소켓 연결 종료");
      setIsConnected(false);
    };

    websocket.onerror = (error) => {
      console.log("❌ 웹소켓 에러:", error);
    };

    setWs(websocket);

    return () => {
      websocket.close();
    };
  }, []);

  // 메시지 전송
  const sendMessage = () => {
    if (ws && inputMessage.trim()) {
      ws.send(
        JSON.stringify({
          type: "message",
          content: inputMessage,
        })
      );
      setInputMessage("");
    }
  };

  // 연결 상태 확인
  const ping = () => {
    if (ws) {
      ws.send(
        JSON.stringify({
          type: "ping",
        })
      );
    }
  };

  return (
    <div style={{ padding: "20px" }}>
      <h2>채팅방</h2>

      {/* 연결 상태 */}
      <div style={{ marginBottom: "10px" }}>
        상태: {isConnected ? "✅ 연결됨" : "❌ 연결 안됨"}
        <button onClick={ping} style={{ marginLeft: "10px" }}>
          연결 확인
        </button>
      </div>

      {/* 사용자 목록 */}
      <div style={{ marginBottom: "10px" }}>
        <strong>현재 사용자:</strong> {roomUsers.join(", ")}
      </div>

      {/* 메시지 목록 */}
      <div
        style={{
          height: "300px",
          border: "1px solid #ccc",
          overflow: "auto",
          padding: "10px",
          marginBottom: "10px",
        }}
      >
        {messages.map((msg, index) => (
          <div key={index} style={{ marginBottom: "5px" }}>
            <strong>{msg.user_id}:</strong> {msg.content}
            <small style={{ color: "#666" }}>
              ({new Date(msg.timestamp).toLocaleTimeString()})
            </small>
          </div>
        ))}
      </div>

      {/* 메시지 입력 */}
      <div>
        <input
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyPress={(e) => e.key === "Enter" && sendMessage()}
          placeholder="메시지를 입력하세요..."
          style={{ width: "300px", padding: "5px" }}
        />
        <button
          onClick={sendMessage}
          style={{ marginLeft: "10px", padding: "5px 10px" }}
        >
          전송
        </button>
      </div>
    </div>
  );
}

export default ChatComponent;
```

### JavaScript 순수 구현 예시

```javascript
class ChatClient {
  constructor(userId, roomId = "general") {
    this.userId = userId;
    this.roomId = roomId;
    this.ws = null;
    this.messages = [];
    this.onMessage = null;
    this.onUserJoined = null;
    this.onUserLeft = null;
  }

  // WebSocket 연결
  connect() {
    const url = `ws://localhost:8001/ws?user_id=${this.userId}&room_id=${this.roomId}`;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      console.log("✅ 채팅 서버에 연결되었습니다.");
    };

    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleMessage(data);
    };

    this.ws.onclose = () => {
      console.log("❌ 채팅 서버 연결이 종료되었습니다.");
    };

    this.ws.onerror = (error) => {
      console.log("❌ 채팅 서버 연결 오류:", error);
    };
  }

  // 메시지 처리
  handleMessage(data) {
    switch (data.type) {
      case "connection_established":
        console.log("연결 성공:", data.message);
        break;

      case "user_joined":
        console.log("사용자 입장:", data.user_id);
        if (this.onUserJoined) this.onUserJoined(data);
        break;

      case "user_left":
        console.log("사용자 퇴장:", data.user_id);
        if (this.onUserLeft) this.onUserLeft(data);
        break;

      case "message":
        this.messages.push(data);
        if (this.onMessage) this.onMessage(data);
        break;

      case "room_users":
        console.log("현재 사용자:", data.users);
        break;
    }
  }

  // 메시지 전송
  sendMessage(content) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(
        JSON.stringify({
          type: "message",
          content: content,
        })
      );
    }
  }

  // 연결 상태 확인
  ping() {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(
        JSON.stringify({
          type: "ping",
        })
      );
    }
  }

  // 연결 종료
  disconnect() {
    if (this.ws) {
      this.ws.close();
    }
  }
}

// 사용 예시
const chat = new ChatClient("user123", "general");

chat.onMessage = (data) => {
  console.log("새 메시지:", data.content);
};

chat.onUserJoined = (data) => {
  console.log("새 사용자 입장:", data.user_id);
};

chat.connect();

// 메시지 전송
chat.sendMessage("안녕하세요!");
```

## 🧪 테스트 방법

### 1. API 테스트

```bash
# 서비스 상태 확인
curl http://localhost:8001/

# 헬스 체크
curl http://localhost:8001/health

# 채팅방 목록
curl http://localhost:8001/api/chat/rooms
```

### 2. WebSocket 테스트

```javascript
// 브라우저 개발자 도구에서
const ws = new WebSocket(
  "ws://localhost:8001/ws?user_id=testuser&room_id=general"
);
ws.onmessage = (e) => console.log(JSON.parse(e.data));
ws.send(JSON.stringify({ type: "message", content: "테스트 메시지" }));
```

## ⚠️ 주의사항

1. **CORS 설정**: 현재 `localhost:3000`, `localhost:5173`에서 접근 가능
2. **연결 제한**: 채팅방당 최대 10명 (아직 미구현)
3. **메시지 저장**: 현재는 메모리에만 저장, 영구 저장 미구현
4. **인증**: 현재는 사용자 ID만 사용, 실제 인증 미구현

## 📞 문의사항

- **담당자**: [당신의 이름]
- **이메일**: [이메일 주소]
- **슬랙**: [슬랙 채널]

---

**마지막 업데이트**: 2024-01-15
**버전**: 1.0.0
