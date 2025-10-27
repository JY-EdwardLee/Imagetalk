# 🚀 채팅 서비스 프론트엔드 협업 가이드

## 📋 서비스 개요

### **서비스 정보**

- **서비스명**: Chat Service (Project-based)
- **포트**: 8001
- **기능**: 실시간 채팅, 프로젝트(채팅방) 관리
- **기술스택**: FastAPI + WebSocket + Kafka

### **주요 기능**

1. **실시간 채팅**: WebSocket 기반 양방향 통신
2. **프로젝트 기반 채팅**: 프로젝트별 채팅방 관리
3. **사용자 관리**: 입장/퇴장, 온라인 상태 관리
4. **메시지 전송**: 텍스트 메시지, 시스템 메시지

---

## 🌐 API 엔드포인트

### **1. 기본 정보**

```http
GET /chat/
```

**응답:**

```json
{
  "service": "Chat Service (Project-based)",
  "status": "running",
  "port": 8001,
  "description": "실시간 채팅 서비스 - WebSocket + Kafka 기반",
  "active_projects": 2,
  "total_connections": 5
}
```

### **2. 헬스 체크**

```http
GET /chat/health
```

**응답:**

```json
{
  "status": "healthy",
  "active_connections": 5,
  "active_projects": 2,
  "projects": ["1", "2"]
}
```

### **3. 프로젝트(채팅방) 목록**

```http
GET /chat/projects
```

**응답:**

```json
{
  "projects": [
    {
      "project_id": "1",
      "user_count": 3,
      "max_users": 10
    },
    {
      "project_id": "2",
      "user_count": 2,
      "max_users": 10
    }
  ]
}
```

### **4. 특정 프로젝트 사용자 목록**

```http
GET /chat/projects/{project_id}/users
```

**예시:**

```http
GET /chat/projects/1/users
```

**응답:**

```json
{
  "project_id": 1,
  "users": ["123", "456", "789"],
  "user_count": 3
}
```

### **5. 메시지 전송 (테스트용)**

```http
POST /chat/send-message
Content-Type: application/json
```

**요청 데이터:**

```json
{
  "user_id": 123,
  "project_id": 1,
  "content": "안녕하세요!"
}
```

**응답:**

```json
{
  "message": "메시지가 백그라운드에서 전송됩니다.",
  "status": "success",
  "user_id": 123,
  "project_id": 1,
  "content": "안녕하세요!"
}
```

---

## 🔌 WebSocket 연결

### **연결 URL**

```javascript
const wsUrl = `ws://localhost:8001/ws?user_id=${userId}&project_id=${projectId}`;
const ws = new WebSocket(wsUrl);
```

### **연결 예시**

```javascript
// 사용자 123이 프로젝트 1에 연결
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
```

### **WebSocket 이벤트 처리**

```javascript
ws.onopen = function (event) {
  console.log("✅ WebSocket 연결 성공");
};

ws.onmessage = function (event) {
  const data = JSON.parse(event.data);
  console.log("📨 메시지 수신:", data);
};

ws.onclose = function (event) {
  console.log("❌ WebSocket 연결 종료");
};

ws.onerror = function (error) {
  console.log("❌ WebSocket 오류:", error);
};
```

---

## 📨 메시지 형식

### **1. 클라이언트 → 서버 (메시지 전송)**

```json
{
  "type": "message",
  "content": "안녕하세요!"
}
```

### **2. 서버 → 클라이언트 (메시지 수신)**

```json
{
  "type": "message",
  "user_id": "123",
  "room_id": "1",
  "content": "안녕하세요!",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### **3. 시스템 메시지**

```json
{
  "type": "user_joined",
  "user_id": "456",
  "room_id": "1",
  "message": "사용자 456이 입장했습니다.",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### **4. Ping/Pong (연결 상태 확인)**

```json
// 클라이언트 → 서버
{
  "type": "ping"
}

// 서버 → 클라이언트
{
  "type": "pong",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

---

## 🎯 프론트엔드 구현 예시

### **1. React 컴포넌트 예시**

```jsx
import React, { useState, useEffect, useRef } from "react";

const ChatComponent = ({ userId, projectId }) => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState("");
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    // WebSocket 연결
    const ws = new WebSocket(
      `ws://localhost:8001/ws?user_id=${userId}&project_id=${projectId}`
    );
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      console.log("✅ WebSocket 연결 성공");
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMessages((prev) => [...prev, data]);
    };

    ws.onclose = () => {
      setIsConnected(false);
      console.log("❌ WebSocket 연결 종료");
    };

    return () => {
      ws.close();
    };
  }, [userId, projectId]);

  const sendMessage = () => {
    if (wsRef.current && isConnected && inputMessage.trim()) {
      const message = {
        type: "message",
        content: inputMessage,
      };

      wsRef.current.send(JSON.stringify(message));
      setInputMessage("");
    }
  };

  return (
    <div className="chat-container">
      <div className="status">상태: {isConnected ? "연결됨" : "연결 안됨"}</div>

      <div className="messages">
        {messages.map((msg, index) => (
          <div key={index} className="message">
            <strong>{msg.user_id}:</strong> {msg.content}
          </div>
        ))}
      </div>

      <div className="input-area">
        <input
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyPress={(e) => e.key === "Enter" && sendMessage()}
          placeholder="메시지를 입력하세요..."
        />
        <button onClick={sendMessage}>전송</button>
      </div>
    </div>
  );
};

export default ChatComponent;
```

### **2. React Hook 예시**

```jsx
import { useState, useEffect, useRef } from "react";

export const useChat = (userId, projectId) => {
  const [messages, setMessages] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    const ws = new WebSocket(
      `ws://localhost:8001/ws?user_id=${userId}&project_id=${projectId}`
    );
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      console.log("✅ WebSocket 연결 성공");
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMessages((prev) => [...prev, data]);
    };

    ws.onclose = () => {
      setIsConnected(false);
      console.log("❌ WebSocket 연결 종료");
    };

    return () => ws.close();
  }, [userId, projectId]);

  const sendMessage = (content) => {
    if (wsRef.current && isConnected) {
      const message = {
        type: "message",
        content: content,
      };
      wsRef.current.send(JSON.stringify(message));
    }
  };

  return { messages, isConnected, sendMessage };
};
```

### **3. React 컴포넌트 사용 예시**

```jsx
import React, { useState } from "react";
import { useChat } from "./useChat";

const ChatRoom = ({ userId, projectId }) => {
  const [inputMessage, setInputMessage] = useState("");
  const { messages, isConnected, sendMessage } = useChat(userId, projectId);

  const handleSendMessage = () => {
    if (inputMessage.trim()) {
      sendMessage(inputMessage);
      setInputMessage("");
    }
  };

  return (
    <div className="chat-room">
      <div className="status">상태: {isConnected ? "연결됨" : "연결 안됨"}</div>

      <div className="messages">
        {messages.map((msg, index) => (
          <div key={index} className="message">
            <strong>{msg.user_id}:</strong> {msg.content}
          </div>
        ))}
      </div>

      <div className="input-area">
        <input
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyPress={(e) => e.key === "Enter" && handleSendMessage()}
          placeholder="메시지를 입력하세요..."
        />
        <button onClick={handleSendMessage}>전송</button>
      </div>
    </div>
  );
};

export default ChatRoom;
```

---

## 📊 React 프로젝트 구조

### **권장 폴더 구조**

```
src/
├── components/
│   ├── ChatRoom.jsx
│   ├── MessageList.jsx
│   ├── MessageInput.jsx
│   └── UserList.jsx
├── hooks/
│   ├── useChat.js
│   └── useWebSocket.js
├── services/
│   ├── chatService.js
│   └── apiService.js
├── utils/
│   ├── messageUtils.js
│   └── constants.js
└── App.js
```

### **필요한 패키지**

```json
{
  "dependencies": {
    "react": "^18.0.0",
    "react-dom": "^18.0.0",
    "react-window": "^1.8.6",
    "react-redux": "^8.0.0",
    "@reduxjs/toolkit": "^1.9.0"
  }
}
```

---

## 🚨 에러 처리

### **1. WebSocket 연결 실패**

```javascript
ws.onerror = function (error) {
  console.error("WebSocket 연결 오류:", error);
  // 재연결 로직 구현
  setTimeout(() => {
    connect();
  }, 5000);
};
```

### **2. API 에러 응답**

```json
{
  "detail": "메시지 전송 실패: Kafka 연결 오류",
  "status_code": 500
}
```

### **3. 일반적인 에러 코드**

- **400**: 잘못된 요청 데이터
- **404**: 리소스를 찾을 수 없음
- **500**: 서버 내부 오류
- **503**: 서비스 사용 불가

---

## 🧪 테스트 방법

### **1. 브라우저 테스트**

```html
<!-- test_websocket.html 접속 -->
http://localhost:8001/test_websocket.html
```

### **2. API 테스트**

```bash
# 헬스 체크
curl http://localhost:8001/chat/health

# 프로젝트 목록
curl http://localhost:8001/chat/projects

# 메시지 전송
curl -X POST http://localhost:8001/chat/send-message \
  -H "Content-Type: application/json" \
  -d '{"user_id": 123, "project_id": 1, "content": "테스트 메시지"}'
```

### **3. WebSocket 테스트**

```javascript
// 브라우저 개발자 도구에서 실행
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
ws.onopen = () => console.log("연결됨");
ws.onmessage = (e) => console.log("메시지:", JSON.parse(e.data));
ws.send(JSON.stringify({ type: "message", content: "테스트" }));
```

---

## 📞 연락처 및 지원

### **개발팀 연락처**

- **백엔드 담당**: [담당자명]
- **이메일**: [이메일주소]
- **슬랙**: [슬랙채널]

### **문서 업데이트**

- **최종 업데이트**: 2024-01-01
- **버전**: 1.0.0
- **다음 업데이트 예정**: [날짜]

---

## 🔄 버전 관리

### **현재 버전**: v1.0.0

- ✅ WebSocket 실시간 채팅
- ✅ 프로젝트 기반 채팅방
- ✅ 사용자 입장/퇴장 관리
- ✅ 메시지 전송/수신
- ✅ React Hook 기반 구현
- ✅ Context API 지원
- ✅ Redux Toolkit 지원

### **다음 버전 예정**: v1.1.0

- 🔄 파일 업로드
- 🔄 메시지 수정/삭제
- 🔄 사용자 프로필
- 🔄 알림 기능
- 🔄 React Query 통합
- 🔄 TypeScript 지원

---

**🎉 프론트엔드 팀원과의 협업을 위한 완벽한 가이드입니다!**
