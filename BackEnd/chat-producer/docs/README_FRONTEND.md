# 🚀 채팅 서비스 프론트엔드 연동 가이드

## 📋 빠른 요약

### 서버 정보

- **URL**: `http://localhost:8001`
- **WebSocket**: `ws://localhost:8001/ws`
- **담당자**: [당신의 이름]

### 핵심 연결 코드

```javascript
// WebSocket 연결
const ws = new WebSocket(
  "ws://localhost:8001/ws?user_id=사용자ID&room_id=채팅방ID"
);

// 메시지 수신
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log("받은 메시지:", data);
};

// 메시지 전송
ws.send(
  JSON.stringify({
    type: "message",
    content: "안녕하세요!",
  })
);
```

## 🎯 필수 구현 사항

### 1. WebSocket 연결

- 사용자 ID와 채팅방 ID로 연결
- 연결 상태 관리 (연결됨/연결 안됨)
- 자동 재연결 로직

### 2. 메시지 처리

- **일반 메시지**: 사용자가 보낸 채팅
- **시스템 메시지**: 입장/퇴장 알림
- **연결 메시지**: 서버 연결 확인

### 3. UI 구성

- 메시지 목록 (스크롤 가능)
- 메시지 입력창
- 연결 상태 표시
- 현재 사용자 목록

## 📨 메시지 타입별 처리

| 타입                     | 설명        | 처리 방법            |
| ------------------------ | ----------- | -------------------- |
| `connection_established` | 연결 성공   | 연결 상태 업데이트   |
| `user_joined`            | 사용자 입장 | 시스템 메시지 표시   |
| `user_left`              | 사용자 퇴장 | 시스템 메시지 표시   |
| `message`                | 채팅 메시지 | 메시지 목록에 추가   |
| `room_users`             | 사용자 목록 | 현재 사용자 업데이트 |

## 🧪 테스트 방법

### 1. 서버 상태 확인

```bash
curl http://localhost:8001/
```

### 2. 브라우저에서 테스트

```javascript
// 개발자 도구 Console에서
const ws = new WebSocket(
  "ws://localhost:8001/ws?user_id=testuser&room_id=general"
);
ws.onmessage = (e) => console.log(JSON.parse(e.data));
```

### 3. 다중 사용자 테스트

- 브라우저 2개 열기
- 각각 다른 사용자 ID로 연결
- 메시지 주고받기 확인

## 📁 파일 구조

```
BackEnd/chat_producer/
├── main.py                    # 서버 코드
├── API_SPECIFICATION.md       # 상세 API 명세서
├── FRONTEND_EXAMPLES.md       # 프론트엔드 예시 코드
└── README_FRONTEND.md         # 이 파일
```

## 🚨 주의사항

1. **CORS 설정**: 현재 `localhost:3000`, `localhost:5173`만 허용
2. **연결 제한**: 채팅방당 최대 10명 (미구현)
3. **메시지 저장**: 현재는 메모리에만 저장
4. **인증**: 현재는 사용자 ID만 사용

## 📞 문의사항

- **담당자**: [당신의 이름]
- **이메일**: [이메일 주소]
- **슬랙**: [슬랙 채널]

---

**상세한 구현 방법은 `FRONTEND_EXAMPLES.md`를 참고하세요!** 📚
