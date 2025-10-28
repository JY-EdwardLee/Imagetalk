/**
 * Socket.io 사용 예시
 *
 * 이 파일은 socket.js와 useSocket.js의 사용 방법을 보여줍니다.
 */

// ============================================
// 1. 순수 JavaScript에서 사용하기 (utils/socket.js)
// ============================================

import { initSocket, connectSocket, disconnectSocket, emitSocketEvent, onSocketEvent, offSocketEvent } from './socket';

// Socket 초기화 및 연결
export const setupSocket = () => {
   initSocket();
   connectSocket();

   // 이벤트 리스너 등록
   onSocketEvent('message', data => {
      console.log('Received message:', data);
   });

   onSocketEvent('notification', data => {
      console.log('Received notification:', data);
   });
};

// 메시지 전송
export const sendMessage = message => {
   emitSocketEvent('sendMessage', { message });
};

// Socket 연결 해제
export const cleanupSocket = () => {
   offSocketEvent('message');
   offSocketEvent('notification');
   disconnectSocket();
};

// ============================================
// 2. React 컴포넌트에서 사용하기 (hooks/useSocket.js)
// ============================================

/*
// 예시 1: 기본 사용법
import { useSocket, useSocketEvent } from '../hooks/useSocket';

function ChatComponent() {
  const { emit } = useSocket();

  // 메시지 수신 이벤트 리스너
  useSocketEvent('message', (data) => {
    console.log('Received message:', data);
  });

  // 메시지 전송
  const sendMessage = (message) => {
    emit('sendMessage', { message });
  };

  return (
    <div>
      <button onClick={() => sendMessage('Hello!')}>Send Message</button>
    </div>
  );
}

// 예시 2: 여러 이벤트 리스너 등록
import { useSocket, useSocketEvents } from '../hooks/useSocket';
import { useState } from 'react';

function NotificationComponent() {
  const [messages, setMessages] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const { emit } = useSocket();

  // 여러 이벤트 리스너 등록
  useSocketEvents({
    message: (data) => {
      setMessages((prev) => [...prev, data]);
    },
    notification: (data) => {
      setNotifications((prev) => [...prev, data]);
    },
    userJoined: (data) => {
      console.log('User joined:', data);
    },
    userLeft: (data) => {
      console.log('User left:', data);
    },
  });

  return (
    <div>
      <h2>Messages: {messages.length}</h2>
      <h2>Notifications: {notifications.length}</h2>
    </div>
  );
}

// 예시 3: 수동 연결 제어
import { useSocket } from '../hooks/useSocket';
import { useEffect } from 'react';

function ManualConnectionComponent() {
  const { connect, disconnect, emit } = useSocket({
    autoConnect: false, // 자동 연결 비활성화
    autoDisconnect: false, // 자동 연결 해제 비활성화
  });

  useEffect(() => {
    // 특정 조건에서만 연결
    const shouldConnect = true; // 실제 로직으로 대체
    if (shouldConnect) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return <div>Manual Connection</div>;
}

// 예시 4: 응답 대기 (Promise 기반)
import { useSocket } from '../hooks/useSocket';

function AckComponent() {
  const { emitWithAck } = useSocket();

  const sendMessageWithAck = async () => {
    try {
      const response = await emitWithAck('sendMessage', { message: 'Hello!' }, 5000);
      console.log('Server response:', response);
    } catch (error) {
      console.error('Error:', error);
    }
  };

  return (
    <div>
      <button onClick={sendMessageWithAck}>Send with Acknowledgment</button>
    </div>
  );
}

// 예시 5: 전역 Socket 관리 (App.jsx)
import { useSocket } from '../hooks/useSocket';
import { useEffect } from 'react';

function App() {
  const { socket } = useSocket();

  useEffect(() => {
    const socketInstance = socket();
    
    if (socketInstance) {
      console.log('Socket initialized:', socketInstance.id);
    }
  }, [socket]);

  return (
    <div>
      <ChatComponent />
      <NotificationComponent />
    </div>
  );
}
*/

// ============================================
// 3. 실제 사용 시나리오
// ============================================

/*
// 시나리오 1: 실시간 채팅
function ChatRoom({ roomId }) {
  const [messages, setMessages] = useState([]);
  const { emit } = useSocket();

  // 방 입장
  useEffect(() => {
    emit('joinRoom', { roomId });
    return () => {
      emit('leaveRoom', { roomId });
    };
  }, [roomId, emit]);

  // 메시지 수신
  useSocketEvent('message', (data) => {
    setMessages((prev) => [...prev, data]);
  });

  // 메시지 전송
  const sendMessage = (text) => {
    emit('sendMessage', { roomId, text });
  };

  return (
    <div>
      {messages.map((msg, idx) => (
        <div key={idx}>{msg.text}</div>
      ))}
      <input onKeyPress={(e) => e.key === 'Enter' && sendMessage(e.target.value)} />
    </div>
  );
}

// 시나리오 2: 실시간 알림
function NotificationBell() {
  const [count, setCount] = useState(0);

  useSocketEvent('notification', (data) => {
    setCount((prev) => prev + 1);
    // 알림 표시 로직
  });

  return (
    <div>
      🔔 {count > 0 && <span>{count}</span>}
    </div>
  );
}

// 시나리오 3: 실시간 협업 (Canvas, Document 등)
function CollaborativeCanvas() {
  const { emit } = useSocket();

  useSocketEvents({
    'canvas:draw': (data) => {
      // 다른 사용자의 그리기 반영
    },
    'canvas:clear': () => {
      // 캔버스 초기화
    },
    'user:cursor': (data) => {
      // 다른 사용자의 커서 위치 표시
    },
  });

  const handleDraw = (drawData) => {
    emit('canvas:draw', drawData);
  };

  return <canvas onMouseMove={handleDraw} />;
}
*/
