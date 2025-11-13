# 알림 시스템 API 명세서

## 개요
이 문서는 실시간 알림 시스템의 프론트엔드 연동 명세서입니다.
- **서비스**: chat-producer
- **포트**: 8001
- **Base URL**: `http://localhost:8001` (로컬), `https://api.example.com` (운영)

---

## 1. Socket.IO 연결

### 1.1 연결 설정

```javascript
import { io } from 'socket.io-client';

// Socket.IO 연결
const socket = io('http://localhost:8001', {
  transports: ['websocket', 'polling'],
  withCredentials: true,  // 쿠키 전송 (JWT 인증용)
  autoConnect: false
});

// 연결 시 JWT 토큰은 쿠키로 자동 전송됨
socket.connect();
```

### 1.2 연결 이벤트

```javascript
// 연결 성공
socket.on('connect', () => {
  console.log('Socket.IO 연결 성공');
});

// 연결 실패
socket.on('connect_error', (error) => {
  console.error('Socket.IO 연결 실패:', error);
});

// 연결 해제
socket.on('disconnect', (reason) => {
  console.log('Socket.IO 연결 해제:', reason);
});
```

**중요**: Socket.IO 연결 시 자동으로 사용자별 Room(`user_id`)에 join되며, 해당 Room으로 알림이 전송됩니다.

---

## 2. 실시간 알림 수신 (Socket.IO)

### 2.1 알림 이벤트 리스너

```javascript
socket.on('notification', (data) => {
  console.log('📬 알림 수신:', data);
  
  // 알림 타입에 따른 처리
  switch(data.type) {
    case 'FRIEND_REQUEST':
      handleFriendRequestNotification(data);
      break;
    case 'FRIEND_REQUEST_ACCEPTED':
      handleFriendRequestAcceptedNotification(data);
      break;
    case 'SCHEDULE_ENDING':
      handleScheduleNotification(data);
      break;
  }
});
```

### 2.2 알림 데이터 구조

```typescript
interface NotificationData {
  notification_id: number;      // 알림 ID
  type: string;                  // 알림 타입: "FRIEND_REQUEST" | "FRIEND_REQUEST_ACCEPTED" | "SCHEDULE_ENDING"
  title: string;                 // 알림 제목
  content: string;               // 알림 내용
  related_id: number | null;     // 관련 ID (friend_id 또는 schedule_id)
  created_at: string;             // 생성 시간 (ISO 8601 형식)
  is_read: boolean;               // 읽음 여부
}
```

### 2.3 알림 타입별 상세

#### 2.3.1 친구요청 알림 (FRIEND_REQUEST)

**발생 시점**: 다른 사용자가 친구 요청을 보낼 때

```javascript
{
  notification_id: 123,
  type: "FRIEND_REQUEST",
  title: "친구 요청",
  content: "홍길동님이 친구 요청을 보냈습니다",
  related_id: 456,  // friend_id
  created_at: "2024-01-15T10:30:00.000Z",
  is_read: false
}
```

**처리 예시**:
```javascript
function handleFriendRequestNotification(data) {
  // 헤더에 알림 배지 표시
  updateNotificationBadge();
  
  // 알림 목록에 추가
  addNotificationToList(data);
  
  // 토스트 알림 표시
  showToast(data.title, data.content);
}
```

#### 2.3.2 친구요청수락 알림 (FRIEND_REQUEST_ACCEPTED)

**발생 시점**: 보낸 친구 요청이 수락될 때

```javascript
{
  notification_id: 124,
  type: "FRIEND_REQUEST_ACCEPTED",
  title: "친구 요청 수락",
  content: "홍길동님이 친구 요청을 수락했습니다",
  related_id: 456,  // friend_id
  created_at: "2024-01-15T11:00:00.000Z",
  is_read: false
}
```

**처리 예시**:
```javascript
function handleFriendRequestAcceptedNotification(data) {
  // 헤더에 알림 배지 표시
  updateNotificationBadge();
  
  // 친구 목록 새로고침
  refreshFriendList();
  
  // 토스트 알림 표시
  showToast(data.title, data.content);
}
```

#### 2.3.3 일정 알림 (SCHEDULE_ENDING)

**발생 시점**: 
- Socket.IO 연결 시 오늘 끝나는 일정이 있으면 자동으로 전송
- 일정이 오늘 끝나는 경우 실시간으로 전송

```javascript
{
  notification_id: 125,
  type: "SCHEDULE_ENDING",
  title: "일정 종료 알림",
  content: "프로젝트 회의가 오늘 18:00에 종료됩니다",
  related_id: 789,  // schedule_id
  created_at: "2024-01-15T09:00:00.000Z",
  is_read: false
}
```

**처리 예시**:
```javascript
function handleScheduleNotification(data) {
  // 헤더에 알림 배지 표시
  updateNotificationBadge();
  
  // 일정 목록에 표시
  highlightSchedule(data.related_id);
  
  // 토스트 알림 표시
  showToast(data.title, data.content);
}
```

---

## 3. REST API

### 3.1 알림 목록 조회

**엔드포인트**: `GET /api/chat/notifications`

**인증**: JWT 토큰 (쿠키 또는 Authorization 헤더)

**Query Parameters**:
- `limit` (optional): 조회할 최대 개수 (기본값: 50, 최소: 1, 최대: 100)
- `offset` (optional): 건너뛸 개수 (기본값: 0, 최소: 0)
- `is_read` (optional): 읽음 여부 필터 (true: 읽음만, false: 안 읽음만, null: 전체)

**요청 예시**:
```javascript
// 읽지 않은 알림만 조회
const response = await fetch('http://localhost:8001/api/chat/notifications?limit=50&offset=0&is_read=false', {
  method: 'GET',
  headers: {
    'Content-Type': 'application/json',
  },
  credentials: 'include'  // 쿠키 전송
});

const data = await response.json();
```

**응답 예시**:
```json
{
  "notifications": [
    {
      "notification_id": 123,
      "user_id": 1,
      "type": "FRIEND_REQUEST",
      "title": "친구 요청",
      "content": "홍길동님이 친구 요청을 보냈습니다",
      "related_id": 456,
      "is_read": false,
      "created_at": "2024-01-15T10:30:00.000Z"
    },
    {
      "notification_id": 124,
      "user_id": 1,
      "type": "SCHEDULE_ENDING",
      "title": "일정 종료 알림",
      "content": "프로젝트 회의가 오늘 18:00에 종료됩니다",
      "related_id": 789,
      "is_read": false,
      "created_at": "2024-01-15T09:00:00.000Z"
    }
  ],
  "total_count": 10,
  "unread_count": 5,
  "limit": 50,
  "offset": 0
}
```

**응답 필드 설명**:
- `notifications`: 알림 목록 (최신순 정렬)
- `total_count`: 전체 알림 개수
- `unread_count`: 읽지 않은 알림 개수
- `limit`: 요청한 최대 개수
- `offset`: 요청한 건너뛴 개수

---

### 3.2 개별 알림 읽음 처리

**엔드포인트**: `PATCH /api/chat/notifications/{notification_id}/read`

**인증**: JWT 토큰 (쿠키 또는 Authorization 헤더)

**Path Parameters**:
- `notification_id`: 읽음 처리할 알림 ID

**요청 예시**:
```javascript
const response = await fetch('http://localhost:8001/api/chat/notifications/123/read', {
  method: 'PATCH',
  headers: {
    'Content-Type': 'application/json',
  },
  credentials: 'include'
});

const data = await response.json();
```

**응답 예시**:
```json
{
  "message": "알림이 읽음 처리되었습니다",
  "notification_id": 123,
  "is_read": true
}
```

**에러 응답**:
- `404`: 알림을 찾을 수 없음
- `401`: 인증 실패
- `500`: 서버 오류

---

### 3.3 전체 알림 읽음 처리

**엔드포인트**: `PATCH /api/chat/notifications/read-all`

**인증**: JWT 토큰 (쿠키 또는 Authorization 헤더)

**요청 예시**:
```javascript
const response = await fetch('http://localhost:8001/api/chat/notifications/read-all', {
  method: 'PATCH',
  headers: {
    'Content-Type': 'application/json',
  },
  credentials: 'include'
});

const data = await response.json();
```

**응답 예시**:
```json
{
  "message": "5개의 알림이 읽음 처리되었습니다",
  "updated_count": 5
}
```

**응답 필드 설명**:
- `message`: 처리 결과 메시지
- `updated_count`: 읽음 처리된 알림 개수

---

## 4. 프론트엔드 구현 가이드

### 4.1 알림 상태 관리

```javascript
// 알림 상태 관리 (React 예시)
const [notifications, setNotifications] = useState([]);
const [unreadCount, setUnreadCount] = useState(0);

// 알림 목록 조회
const loadNotifications = async () => {
  const response = await fetch('http://localhost:8001/api/chat/notifications?limit=50&offset=0', {
    credentials: 'include'
  });
  const data = await response.json();
  setNotifications(data.notifications);
  setUnreadCount(data.unread_count);
};

// Socket.IO 알림 수신
useEffect(() => {
  if (socket) {
    socket.on('notification', (data) => {
      // 새 알림 추가
      setNotifications(prev => [data, ...prev]);
      setUnreadCount(prev => prev + 1);
      
      // UI 업데이트
      showNotificationToast(data);
    });
    
    return () => {
      socket.off('notification');
    };
  }
}, [socket]);
```

### 4.2 알림 읽음 처리

```javascript
// 개별 알림 읽음 처리
const markAsRead = async (notificationId) => {
  const response = await fetch(`http://localhost:8001/api/chat/notifications/${notificationId}/read`, {
    method: 'PATCH',
    credentials: 'include'
  });
  
  if (response.ok) {
    // 로컬 상태 업데이트
    setNotifications(prev => 
      prev.map(notif => 
        notif.notification_id === notificationId 
          ? { ...notif, is_read: true }
          : notif
      )
    );
    setUnreadCount(prev => Math.max(0, prev - 1));
  }
};

// 전체 알림 읽음 처리
const markAllAsRead = async () => {
  const response = await fetch('http://localhost:8001/api/chat/notifications/read-all', {
    method: 'PATCH',
    credentials: 'include'
  });
  
  if (response.ok) {
    const data = await response.json();
    // 로컬 상태 업데이트
    setNotifications(prev => 
      prev.map(notif => ({ ...notif, is_read: true }))
    );
    setUnreadCount(0);
  }
};
```

### 4.3 알림 UI 컴포넌트 예시

```javascript
// 알림 배지 컴포넌트
function NotificationBadge({ count }) {
  if (count === 0) return null;
  
  return (
    <span className="notification-badge">
      {count > 99 ? '99+' : count}
    </span>
  );
}

// 알림 목록 컴포넌트
function NotificationList({ notifications, onMarkAsRead }) {
  return (
    <div className="notification-list">
      {notifications.map(notif => (
        <div 
          key={notif.notification_id}
          className={`notification-item ${notif.is_read ? 'read' : 'unread'}`}
          onClick={() => !notif.is_read && onMarkAsRead(notif.notification_id)}
        >
          <div className="notification-title">{notif.title}</div>
          <div className="notification-content">{notif.content}</div>
          <div className="notification-time">
            {formatDate(notif.created_at)}
          </div>
        </div>
      ))}
    </div>
  );
}
```

---

## 5. 에러 처리

### 5.1 일반적인 에러 코드

- `400`: 잘못된 요청 (파라미터 오류 등)
- `401`: 인증 실패 (토큰 없음 또는 만료)
- `404`: 리소스를 찾을 수 없음
- `500`: 서버 내부 오류

### 5.2 에러 처리 예시

```javascript
try {
  const response = await fetch('http://localhost:8001/api/chat/notifications', {
    credentials: 'include'
  });
  
  if (!response.ok) {
    if (response.status === 401) {
      // 인증 실패 - 로그인 페이지로 리다이렉트
      window.location.href = '/login';
    } else if (response.status === 404) {
      // 리소스 없음
      console.error('알림을 찾을 수 없습니다');
    } else {
      // 기타 오류
      const error = await response.json();
      console.error('오류 발생:', error.detail);
    }
    return;
  }
  
  const data = await response.json();
  // 성공 처리
} catch (error) {
  console.error('네트워크 오류:', error);
}
```

---

## 6. 주의사항

1. **Socket.IO 연결**: 
   - 로그인 후 Socket.IO 연결 시 자동으로 알림을 받을 수 있습니다.
   - 연결 해제 시 알림을 받을 수 없으므로, 앱이 활성화되어 있을 때는 항상 연결을 유지해야 합니다.

2. **JWT 토큰**:
   - 모든 REST API 요청 시 JWT 토큰이 필요합니다.
   - 쿠키로 자동 전송되거나, Authorization 헤더에 `Bearer {token}` 형식으로 전송할 수 있습니다.

3. **알림 중복**:
   - Socket.IO 연결 시 기존 읽지 않은 알림이 모두 전송됩니다.
   - 같은 알림이 중복으로 표시되지 않도록 `notification_id`를 기준으로 중복 체크를 해야 합니다.

4. **읽음 처리**:
   - 알림을 클릭하거나 확인했을 때 읽음 처리 API를 호출해야 합니다.
   - 읽음 처리하지 않으면 계속 읽지 않은 알림으로 카운트됩니다.

5. **일정 알림**:
   - Socket.IO 연결 시 오늘 끝나는 일정이 있으면 자동으로 알림이 전송됩니다.
   - 실시간으로 일정이 추가되거나 수정되어 오늘 끝나는 일정이 되면 즉시 알림이 전송됩니다.

---

## 7. 테스트

### 7.1 테스트 페이지

- **URL**: `http://localhost:8001/test-schedule-notification`
- **기능**: 스케줄 알림 테스트 페이지 (개발용)

### 7.2 테스트 시나리오

1. **친구 요청 알림 테스트**:
   - 사용자 A가 사용자 B에게 친구 요청 전송
   - 사용자 B의 Socket.IO 클라이언트에서 `notification` 이벤트 수신 확인

2. **친구 요청 수락 알림 테스트**:
   - 사용자 B가 친구 요청 수락
   - 사용자 A의 Socket.IO 클라이언트에서 `notification` 이벤트 수신 확인

3. **일정 알림 테스트**:
   - 오늘 끝나는 일정 생성
   - Socket.IO 연결 시 자동으로 알림 수신 확인

4. **읽음 처리 테스트**:
   - 알림 목록 조회
   - 개별 알림 읽음 처리
   - 전체 알림 읽음 처리

---

## 8. 변경 이력

- **2024-01-15**: 초기 명세서 작성
  - Socket.IO 실시간 알림 수신
  - REST API 알림 조회 및 읽음 처리
  - 친구요청, 친구요청수락, 일정알림 지원

---

## 문의

문제가 발생하거나 질문이 있으시면 개발팀에 문의해주세요.

