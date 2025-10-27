# 📋 API 사용 예시 모음

## 🚀 빠른 시작 가이드

### **1. 서비스 연결 확인**

```bash
curl http://localhost:8001/chat/health
```

### **2. WebSocket 연결 테스트**

```javascript
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
ws.onopen = () => console.log("✅ 연결 성공");
```

---

## 📡 REST API 예시

### **1. 서비스 정보 조회**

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

### **3. 프로젝트 목록 조회**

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

## 🔌 WebSocket 예시

### **1. 기본 연결**

```javascript
const ws = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");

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

### **2. 메시지 전송**

```javascript
// 텍스트 메시지 전송
const message = {
  type: "message",
  content: "안녕하세요!",
};
ws.send(JSON.stringify(message));

// Ping 전송 (연결 상태 확인)
const ping = {
  type: "ping",
};
ws.send(JSON.stringify(ping));
```

### **3. 메시지 수신 처리**

```javascript
ws.onmessage = function (event) {
  const data = JSON.parse(event.data);

  switch (data.type) {
    case "message":
      console.log(`사용자 ${data.user_id}: ${data.content}`);
      break;
    case "user_joined":
      console.log(`사용자 ${data.user_id}가 입장했습니다.`);
      break;
    case "user_left":
      console.log(`사용자 ${data.user_id}가 퇴장했습니다.`);
      break;
    case "pong":
      console.log("Pong 응답 받음");
      break;
  }
};
```

---

## 🎯 프론트엔드 구현 예시

### **1. React Hook 예시**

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

### **2. React Context 예시**

```jsx
import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useRef,
} from "react";

const ChatContext = createContext();

export const ChatProvider = ({ children, userId, projectId }) => {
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

  return (
    <ChatContext.Provider value={{ messages, isConnected, sendMessage }}>
      {children}
    </ChatContext.Provider>
  );
};

export const useChatContext = () => {
  const context = useContext(ChatContext);
  if (!context) {
    throw new Error("useChatContext must be used within ChatProvider");
  }
  return context;
};
```

### **3. React Redux 예시**

```jsx
// chatSlice.js
import { createSlice } from "@reduxjs/toolkit";

const chatSlice = createSlice({
  name: "chat",
  initialState: {
    messages: [],
    isConnected: false,
    ws: null,
  },
  reducers: {
    setConnection: (state, action) => {
      state.isConnected = action.payload;
    },
    addMessage: (state, action) => {
      state.messages.push(action.payload);
    },
    setWebSocket: (state, action) => {
      state.ws = action.payload;
    },
  },
});

export const { setConnection, addMessage, setWebSocket } = chatSlice.actions;
export default chatSlice.reducer;

// ChatService.js
export const initializeChat = (userId, projectId) => (dispatch) => {
  const ws = new WebSocket(
    `ws://localhost:8001/ws?user_id=${userId}&project_id=${projectId}`
  );

  ws.onopen = () => {
    dispatch(setConnection(true));
    console.log("✅ WebSocket 연결 성공");
  };

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    dispatch(addMessage(data));
  };

  ws.onclose = () => {
    dispatch(setConnection(false));
    console.log("❌ WebSocket 연결 종료");
  };

  dispatch(setWebSocket(ws));
};
```

---

## 🧪 테스트 시나리오

### **1. 기본 연결 테스트**

```javascript
// 브라우저 개발자 도구에서 실행
const ws1 = new WebSocket("ws://localhost:8001/ws?user_id=123&project_id=1");
const ws2 = new WebSocket("ws://localhost:8001/ws?user_id=456&project_id=1");

ws1.onopen = () => console.log("사용자 123 연결됨");
ws2.onopen = () => console.log("사용자 456 연결됨");

ws1.onmessage = (e) =>
  console.log("사용자 123이 받은 메시지:", JSON.parse(e.data));
ws2.onmessage = (e) =>
  console.log("사용자 456이 받은 메시지:", JSON.parse(e.data));
```

### **2. 메시지 주고받기 테스트**

```javascript
// 사용자 123이 메시지 전송
ws1.send(
  JSON.stringify({
    type: "message",
    content: "안녕하세요! 사용자 123입니다.",
  })
);

// 사용자 456이 메시지 전송
ws2.send(
  JSON.stringify({
    type: "message",
    content: "안녕하세요! 사용자 456입니다.",
  })
);
```

### **3. API 테스트**

```bash
# 헬스 체크
curl http://localhost:8001/chat/health

# 프로젝트 목록
curl http://localhost:8001/chat/projects

# 특정 프로젝트 사용자 목록
curl http://localhost:8001/chat/projects/1/users

# 메시지 전송
curl -X POST http://localhost:8001/chat/send-message \
  -H "Content-Type: application/json" \
  -d '{"user_id": 123, "project_id": 1, "content": "API 테스트 메시지"}'
```

---

## 🚨 에러 처리 예시

### **1. WebSocket 재연결 로직**

```javascript
class ChatClient {
  constructor(userId, projectId) {
    this.userId = userId;
    this.projectId = projectId;
    this.ws = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 1000;
  }

  connect() {
    try {
      const wsUrl = `ws://localhost:8001/ws?user_id=${this.userId}&project_id=${this.projectId}`;
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        console.log("✅ WebSocket 연결 성공");
        this.reconnectAttempts = 0;
      };

      this.ws.onclose = (event) => {
        console.log("❌ WebSocket 연결 종료:", event.code, event.reason);
        this.handleReconnect();
      };

      this.ws.onerror = (error) => {
        console.error("❌ WebSocket 오류:", error);
      };
    } catch (error) {
      console.error("❌ WebSocket 연결 실패:", error);
      this.handleReconnect();
    }
  }

  handleReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      console.log(
        `🔄 재연결 시도 ${this.reconnectAttempts}/${this.maxReconnectAttempts}`
      );

      setTimeout(() => {
        this.connect();
      }, this.reconnectDelay * this.reconnectAttempts);
    } else {
      console.error("❌ 최대 재연결 시도 횟수 초과");
    }
  }
}
```

### **2. API 에러 처리**

```javascript
async function sendMessage(userId, projectId, content) {
  try {
    const response = await fetch("http://localhost:8001/chat/send-message", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        user_id: userId,
        project_id: projectId,
        content: content,
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    console.log("✅ 메시지 전송 성공:", data);
    return data;
  } catch (error) {
    console.error("❌ 메시지 전송 실패:", error);
    throw error;
  }
}
```

---

## 📊 React 성능 최적화 팁

### **1. React.memo를 활용한 메시지 최적화**

```jsx
import React, { memo } from "react";

const MessageItem = memo(({ message }) => {
  return (
    <div className="message">
      <strong>{message.user_id}:</strong> {message.content}
    </div>
  );
});

const MessageList = ({ messages }) => {
  return (
    <div className="messages">
      {messages.map((msg, index) => (
        <MessageItem key={index} message={msg} />
      ))}
    </div>
  );
};
```

### **2. useCallback을 활용한 함수 최적화**

```jsx
import React, { useCallback, useMemo } from "react";

const ChatRoom = ({ userId, projectId }) => {
  const [messages, setMessages] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef(null);

  const sendMessage = useCallback(
    (content) => {
      if (wsRef.current && isConnected) {
        const message = {
          type: "message",
          content: content,
        };
        wsRef.current.send(JSON.stringify(message));
      }
    },
    [isConnected]
  );

  const messageCount = useMemo(() => messages.length, [messages.length]);

  return (
    <div>
      <div>메시지 수: {messageCount}</div>
      {/* 채팅 UI */}
    </div>
  );
};
```

### **3. 가상 스크롤링 (react-window)**

```jsx
import { FixedSizeList as List } from "react-window";

const VirtualizedMessageList = ({ messages }) => {
  const Row = ({ index, style }) => (
    <div style={style}>
      <div className="message">
        <strong>{messages[index].user_id}:</strong> {messages[index].content}
      </div>
    </div>
  );

  return (
    <List height={400} itemCount={messages.length} itemSize={50}>
      {Row}
    </List>
  );
};
```

---

**🎉 프론트엔드 개발에 필요한 모든 예시가 포함된 완벽한 가이드입니다!**
