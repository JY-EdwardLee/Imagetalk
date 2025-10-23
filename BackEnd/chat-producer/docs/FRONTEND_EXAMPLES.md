# 프론트엔드 개발자를 위한 채팅 서비스 가이드

## 🎯 빠른 시작 가이드

### 1. 서버 실행 확인

```bash
# 백엔드 서버가 실행 중인지 확인
curl http://localhost:8001/
```

### 2. 기본 연결 테스트

```javascript
// 브라우저 개발자 도구 Console에서 실행
const ws = new WebSocket(
  "ws://localhost:8001/ws?user_id=testuser&room_id=general"
);
ws.onmessage = (e) => console.log("받은 메시지:", JSON.parse(e.data));
```

## 📱 React 컴포넌트 예시

### 완전한 채팅 컴포넌트

```jsx
import React, { useState, useEffect, useRef } from "react";

const ChatRoom = ({ userId, roomId = "general" }) => {
  const [ws, setWs] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState("");
  const [isConnected, setIsConnected] = useState(false);
  const [roomUsers, setRoomUsers] = useState([]);
  const messagesEndRef = useRef(null);

  // WebSocket 연결
  useEffect(() => {
    const websocket = new WebSocket(
      `ws://localhost:8001/ws?user_id=${userId}&room_id=${roomId}`
    );

    websocket.onopen = () => {
      console.log("✅ 채팅 서버 연결 성공");
      setIsConnected(true);
    };

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleServerMessage(data);
    };

    websocket.onclose = () => {
      console.log("❌ 채팅 서버 연결 종료");
      setIsConnected(false);
    };

    websocket.onerror = (error) => {
      console.log("❌ 채팅 서버 오류:", error);
    };

    setWs(websocket);

    return () => {
      websocket.close();
    };
  }, [userId, roomId]);

  // 서버 메시지 처리
  const handleServerMessage = (data) => {
    switch (data.type) {
      case "connection_established":
        console.log("연결 성공:", data.message);
        break;

      case "user_joined":
        addSystemMessage(`${data.user_id}님이 입장했습니다.`);
        break;

      case "user_left":
        addSystemMessage(`${data.user_id}님이 퇴장했습니다.`);
        break;

      case "message":
        setMessages((prev) => [...prev, data]);
        break;

      case "room_users":
        setRoomUsers(data.users);
        break;
    }
  };

  // 시스템 메시지 추가
  const addSystemMessage = (content) => {
    const systemMessage = {
      type: "system",
      content: content,
      timestamp: new Date().toISOString(),
      user_id: "system",
    };
    setMessages((prev) => [...prev, systemMessage]);
  };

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

  // 엔터키로 메시지 전송
  const handleKeyPress = (e) => {
    if (e.key === "Enter") {
      sendMessage();
    }
  };

  // 메시지 목록 자동 스크롤
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "500px",
        border: "1px solid #ccc",
        borderRadius: "8px",
        overflow: "hidden",
      }}
    >
      {/* 헤더 */}
      <div
        style={{
          padding: "10px",
          backgroundColor: "#f5f5f5",
          borderBottom: "1px solid #ccc",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <h3>채팅방: {roomId}</h3>
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <span
              style={{
                color: isConnected ? "green" : "red",
                fontSize: "12px",
              }}
            >
              {isConnected ? "● 연결됨" : "● 연결 안됨"}
            </span>
            <span style={{ fontSize: "12px" }}>
              사용자: {roomUsers.length}명
            </span>
          </div>
        </div>
        <div style={{ fontSize: "12px", color: "#666" }}>
          현재 사용자: {roomUsers.join(", ")}
        </div>
      </div>

      {/* 메시지 목록 */}
      <div
        style={{
          flex: 1,
          overflow: "auto",
          padding: "10px",
          backgroundColor: "#fafafa",
        }}
      >
        {messages.map((msg, index) => (
          <div
            key={index}
            style={{
              marginBottom: "8px",
              padding: "8px",
              backgroundColor: msg.type === "system" ? "#e3f2fd" : "white",
              borderRadius: "4px",
              border:
                msg.type === "system"
                  ? "1px solid #bbdefb"
                  : "1px solid #e0e0e0",
            }}
          >
            {msg.type === "system" ? (
              <div
                style={{
                  textAlign: "center",
                  color: "#666",
                  fontSize: "12px",
                  fontStyle: "italic",
                }}
              >
                {msg.content}
              </div>
            ) : (
              <div>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: "4px",
                  }}
                >
                  <strong style={{ color: "#1976d2" }}>{msg.user_id}</strong>
                  <small style={{ color: "#666" }}>
                    {new Date(msg.timestamp).toLocaleTimeString()}
                  </small>
                </div>
                <div>{msg.content}</div>
              </div>
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* 메시지 입력 */}
      <div
        style={{
          padding: "10px",
          borderTop: "1px solid #ccc",
          backgroundColor: "white",
        }}
      >
        <div style={{ display: "flex", gap: "8px" }}>
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="메시지를 입력하세요..."
            style={{
              flex: 1,
              padding: "8px",
              border: "1px solid #ccc",
              borderRadius: "4px",
              outline: "none",
            }}
            disabled={!isConnected}
          />
          <button
            onClick={sendMessage}
            disabled={!isConnected || !inputMessage.trim()}
            style={{
              padding: "8px 16px",
              backgroundColor: isConnected ? "#1976d2" : "#ccc",
              color: "white",
              border: "none",
              borderRadius: "4px",
              cursor: isConnected ? "pointer" : "not-allowed",
            }}
          >
            전송
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatRoom;
```

### 사용 예시

```jsx
// App.jsx
import React from "react";
import ChatRoom from "./ChatRoom";

function App() {
  return (
    <div style={{ padding: "20px" }}>
      <h1>실시간 채팅</h1>
      <ChatRoom userId="user123" roomId="general" />
    </div>
  );
}

export default App;
```

## 🎨 스타일링 예시

### CSS 스타일

```css
/* ChatRoom.css */
.chat-container {
  display: flex;
  flex-direction: column;
  height: 500px;
  border: 1px solid #ddd;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.chat-header {
  padding: 12px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background-color: #f8f9fa;
}

.message {
  margin-bottom: 12px;
  padding: 8px 12px;
  border-radius: 12px;
  max-width: 70%;
  word-wrap: break-word;
}

.message.own {
  background-color: #007bff;
  color: white;
  margin-left: auto;
  text-align: right;
}

.message.other {
  background-color: white;
  color: #333;
  border: 1px solid #e9ecef;
}

.message.system {
  background-color: #e3f2fd;
  color: #1976d2;
  text-align: center;
  font-style: italic;
  font-size: 12px;
  margin: 8px auto;
  max-width: 90%;
}

.chat-input {
  padding: 16px;
  border-top: 1px solid #ddd;
  background-color: white;
  display: flex;
  gap: 8px;
}

.chat-input input {
  flex: 1;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 20px;
  outline: none;
  font-size: 14px;
}

.chat-input input:focus {
  border-color: #007bff;
}

.chat-input button {
  padding: 8px 16px;
  background-color: #007bff;
  color: white;
  border: none;
  border-radius: 20px;
  cursor: pointer;
  font-size: 14px;
}

.chat-input button:hover {
  background-color: #0056b3;
}

.chat-input button:disabled {
  background-color: #ccc;
  cursor: not-allowed;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: #28a745;
}

.status-dot.disconnected {
  background-color: #dc3545;
}
```

## 🔧 유틸리티 함수

### 메시지 포맷팅

```javascript
// utils/chatUtils.js

// 메시지 시간 포맷팅
export const formatMessageTime = (timestamp) => {
  const date = new Date(timestamp);
  const now = new Date();
  const diff = now - date;

  if (diff < 60000) {
    // 1분 미만
    return "방금 전";
  } else if (diff < 3600000) {
    // 1시간 미만
    return `${Math.floor(diff / 60000)}분 전`;
  } else if (diff < 86400000) {
    // 1일 미만
    return date.toLocaleTimeString("ko-KR", {
      hour: "2-digit",
      minute: "2-digit",
    });
  } else {
    return date.toLocaleDateString("ko-KR");
  }
};

// 사용자 이름 색상 생성
export const getUserColor = (userId) => {
  const colors = [
    "#e91e63",
    "#9c27b0",
    "#673ab7",
    "#3f51b5",
    "#2196f3",
    "#03a9f4",
    "#00bcd4",
    "#009688",
    "#4caf50",
    "#8bc34a",
    "#cddc39",
    "#ffeb3b",
  ];

  let hash = 0;
  for (let i = 0; i < userId.length; i++) {
    hash = userId.charCodeAt(i) + ((hash << 5) - hash);
  }

  return colors[Math.abs(hash) % colors.length];
};

// 메시지 타입별 스타일
export const getMessageStyle = (message, currentUserId) => {
  if (message.type === "system") {
    return "system";
  } else if (message.user_id === currentUserId) {
    return "own";
  } else {
    return "other";
  }
};
```

## 🧪 테스트 코드

### Jest 테스트 예시

```javascript
// ChatRoom.test.js
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ChatRoom from "./ChatRoom";

// Mock WebSocket
global.WebSocket = class MockWebSocket {
  constructor(url) {
    this.url = url;
    this.readyState = 1;
    this.onopen = null;
    this.onmessage = null;
    this.onclose = null;
    this.onerror = null;

    // 연결 시뮬레이션
    setTimeout(() => {
      if (this.onopen) this.onopen();
    }, 100);
  }

  send(data) {
    console.log("Mock WebSocket send:", data);
  }

  close() {
    if (this.onclose) this.onclose();
  }
};

describe("ChatRoom", () => {
  test("채팅방이 렌더링된다", () => {
    render(<ChatRoom userId="testuser" roomId="general" />);
    expect(screen.getByText("채팅방: general")).toBeInTheDocument();
  });

  test("메시지 입력이 가능하다", () => {
    render(<ChatRoom userId="testuser" roomId="general" />);
    const input = screen.getByPlaceholderText("메시지를 입력하세요...");
    fireEvent.change(input, { target: { value: "테스트 메시지" } });
    expect(input.value).toBe("테스트 메시지");
  });

  test("엔터키로 메시지 전송이 가능하다", () => {
    render(<ChatRoom userId="testuser" roomId="general" />);
    const input = screen.getByPlaceholderText("메시지를 입력하세요...");
    fireEvent.change(input, { target: { value: "테스트 메시지" } });
    fireEvent.keyPress(input, { key: "Enter", code: "Enter" });
    expect(input.value).toBe("");
  });
});
```

## 📱 모바일 대응

### 반응형 디자인

```css
/* 모바일 대응 */
@media (max-width: 768px) {
  .chat-container {
    height: 100vh;
    border-radius: 0;
  }

  .chat-messages {
    padding: 8px;
  }

  .message {
    max-width: 85%;
    font-size: 14px;
  }

  .chat-input {
    padding: 8px;
  }

  .chat-input input {
    font-size: 16px; /* iOS 줌 방지 */
  }
}
```

## 🚀 배포 시 주의사항

### 환경 변수 설정

```javascript
// config.js
const config = {
  development: {
    chatServerUrl: "ws://localhost:8001/ws",
    apiBaseUrl: "http://localhost:8001",
  },
  production: {
    chatServerUrl: "wss://your-domain.com/ws",
    apiBaseUrl: "https://your-domain.com",
  },
};

export default config[process.env.NODE_ENV || "development"];
```

### WebSocket 재연결 로직

```javascript
// hooks/useWebSocket.js
import { useState, useEffect, useRef } from "react";

export const useWebSocket = (url, options = {}) => {
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = options.maxReconnectAttempts || 5;

  useEffect(() => {
    const connect = () => {
      const ws = new WebSocket(url);

      ws.onopen = () => {
        console.log("WebSocket 연결 성공");
        setIsConnected(true);
        reconnectAttempts.current = 0;
      };

      ws.onclose = () => {
        console.log("WebSocket 연결 종료");
        setIsConnected(false);

        // 자동 재연결
        if (reconnectAttempts.current < maxReconnectAttempts) {
          reconnectAttempts.current++;
          const timeout = Math.pow(2, reconnectAttempts.current) * 1000;
          reconnectTimeoutRef.current = setTimeout(connect, timeout);
        }
      };

      ws.onerror = (error) => {
        console.log("WebSocket 오류:", error);
      };

      setSocket(ws);
    };

    connect();

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (socket) {
        socket.close();
      }
    };
  }, [url, maxReconnectAttempts]);

  return { socket, isConnected };
};
```

---

**이 가이드를 참고하여 프론트엔드 개발을 진행해주세요!** 🚀
