# 브라우저 개발자 도구 Socket.IO 테스트 가이드

## 🚀 빠른 시작

브라우저 개발자 도구(F12) 콘솔에서 아래 코드를 복사하여 붙여넣으세요.

### 1단계: Socket.IO 라이브러리 로드 및 연결 설정

```javascript
// Socket.IO CDN 로드 (이미 로드되어 있다면 생략 가능)
if (!window.io) {
  const script = document.createElement("script");
  script.src = "https://cdn.socket.io/4.7.5/socket.io.min.js";
  script.onload = () => {
    console.log("✅ Socket.IO 라이브러리 로드 완료");
    initChatTest();
  };
  document.head.appendChild(script);
} else {
  initChatTest();
}

// 테스트 설정
function initChatTest() {
  const SOCKET_URL = "http://localhost:8001";
  const USER_ID = 1; // 테스트 사용자 ID
  const PROJECT_ID = 1; // 테스트 프로젝트 ID

  // Socket.IO 연결
  window.testSocket = io(SOCKET_URL, {
    transports: ["websocket"],
    autoConnect: true,
  });

  // 연결 이벤트
  window.testSocket.on("connect", () => {
    console.log("✅ Socket.IO 연결 성공!", window.testSocket.id);

    // 채팅방 입장
    window.testSocket.emit("join_room", {
      room: String(PROJECT_ID),
      user_info: {
        user_id: USER_ID,
        name: "테스트 사용자",
      },
    });
    console.log(`📥 프로젝트 ${PROJECT_ID} 채팅방 입장 요청`);
  });

  // 메시지 수신
  window.testSocket.on("chat_message", (data) => {
    console.log("📨 메시지 수신:", data);
  });

  // 사용자 입장 알림
  window.testSocket.on("user_joined", (data) => {
    console.log("👋 사용자 입장:", data);
  });

  // 사용자 퇴장 알림
  window.testSocket.on("user_left", (data) => {
    console.log("👋 사용자 퇴장:", data);
  });

  // 에러 처리
  window.testSocket.on("error", (data) => {
    console.error("❌ 에러:", data);
  });

  // 글로벌 함수 등록
  window.sendTestMessage = (content) => {
    if (!window.testSocket || !window.testSocket.connected) {
      console.error("❌ Socket.IO가 연결되지 않았습니다.");
      return;
    }

    window.testSocket.emit("send_message", {
      room: String(PROJECT_ID),
      message_data: {
        user_id: USER_ID,
        message_type: "TEXT",
        content: content,
        timestamp: new Date().toISOString(),
      },
    });
    console.log(`📤 메시지 전송: "${content}"`);
  };

  console.log("✅ 테스트 준비 완료!");
  console.log('📝 사용법: sendTestMessage("안녕하세요!")');
}

// Redis/MySQL 확인 함수
window.checkRedis = async (projectId = 1) => {
  try {
    const response = await fetch(
      `http://localhost:8001/chat/test/redis/${projectId}`
    );
    const data = await response.json();
    console.log("📦 Redis 메시지:", data);
    return data;
  } catch (error) {
    console.error("❌ Redis 확인 실패:", error);
  }
};

window.checkMySQL = async (projectId = 1) => {
  try {
    const response = await fetch(
      `http://localhost:8001/chat/test/mysql/${projectId}`
    );
    const data = await response.json();
    console.log("🗄️ MySQL 메시지:", data);
    return data;
  } catch (error) {
    console.error("❌ MySQL 확인 실패:", error);
  }
};

window.checkStatus = async () => {
  try {
    const response = await fetch("http://localhost:8001/chat/test/status");
    const data = await response.json();
    console.log("📊 시스템 상태:", data);
    return data;
  } catch (error) {
    console.error("❌ 상태 확인 실패:", error);
  }
};
```

## 📝 사용 예시

### 메시지 전송

```javascript
sendTestMessage("안녕하세요! 테스트 메시지입니다.");
```

### Redis 확인

```javascript
await checkRedis(1); // 프로젝트 ID 1의 Redis 메시지 확인
```

### MySQL 확인

```javascript
await checkMySQL(1); // 프로젝트 ID 1의 MySQL 메시지 확인
```

### 시스템 상태 확인

```javascript
await checkStatus();
```

## 🔄 전체 테스트 플로우

```javascript
// 1. 메시지 전송
sendTestMessage("Redis와 MySQL 저장 테스트");

// 2. 잠시 대기 후 Redis 확인
setTimeout(async () => {
  console.log("=== Redis 확인 ===");
  await checkRedis(1);
}, 1000);

// 3. 잠시 대기 후 MySQL 확인 (Kafka Consumer 처리 후)
setTimeout(async () => {
  console.log("=== MySQL 확인 ===");
  await checkMySQL(1);
}, 3000);
```

## 🔍 디버깅 팁

### Socket 연결 상태 확인

```javascript
console.log("연결 상태:", window.testSocket?.connected);
console.log("Socket ID:", window.testSocket?.id);
```

### 수신 이벤트 확인

```javascript
// 모든 이벤트 로깅
window.testSocket.onAny((event, ...args) => {
  console.log(`📡 이벤트: ${event}`, args);
});
```

### 연결 해제

```javascript
window.testSocket.disconnect();
```

### 재연결

```javascript
window.testSocket.connect();
```

## ⚠️ 주의사항

1. **서버 주소 확인**: `http://localhost:8001`이 맞는지 확인하세요.
2. **CORS 설정**: 개발 환경에서는 CORS가 허용되어 있어야 합니다.
3. **MySQL 저장 지연**: Kafka Consumer가 메시지를 처리하기까지 약간의 지연이 있을 수 있습니다.
4. **Kafka Consumer 실행**: MySQL에 저장되려면 `chat-consumer` 서비스가 실행 중이어야 합니다.

## 🛠️ 문제 해결

### Socket.IO 연결 실패

- 서버가 실행 중인지 확인: `http://localhost:8001`
- 브라우저 콘솔에서 CORS 오류 확인

### Redis 확인 안됨

- Redis 서버가 실행 중인지 확인
- `checkStatus()`로 Redis 연결 상태 확인

### MySQL 확인 안됨

- Kafka Consumer 서비스가 실행 중인지 확인
- MySQL 데이터베이스 연결 확인
- 약간의 지연 후 다시 확인
