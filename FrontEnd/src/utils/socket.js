import { io } from 'socket.io-client';

// Socket.io 서버 URL 설정
const SOCKET_URL = 'https://dev.ssafy-playcon.co.kr';

// Socket.io 클라이언트 인스턴스
let socket = null;

/**
 * Socket.io 연결 초기화
 * @param {Object} options - Socket.io 연결 옵션
 * @returns {Socket} socket 인스턴스
 */
export const initSocket = (options = {}) => {
   if (socket && socket.connected) {
      console.log('Socket already connected');
      return socket;
   }

   socket = io(SOCKET_URL, {
      path: '/socket.io', // Socket.io 경로 명시
      autoConnect: false, // 수동 연결 제어
      reconnection: true, // 자동 재연결
      reconnectionAttempts: 5, // 재연결 시도 횟수
      reconnectionDelay: 1000, // 재연결 대기 시간 (ms)
      reconnectionDelayMax: 5000, // 최대 재연결 대기 시간
      timeout: 20000, // 연결 타임아웃 (ms)
      transports: ['websocket', 'polling'], // 전송 방식
      withCredentials: true, // 인증 정보 포함
      ...options,
   });

   // 연결 이벤트 리스너
   socket.on('connect', () => {
      console.log('Socket connected:', socket.id);
   });

   socket.on('disconnect', reason => {
      console.log('Socket disconnected:', reason);
   });

   socket.on('connect_error', error => {
      console.error('Socket connection error:', error);
   });

   socket.on('reconnect', attemptNumber => {
      console.log('Socket reconnected after', attemptNumber, 'attempts');
   });

   socket.on('reconnect_failed', () => {
      console.error('Socket reconnection failed');
   });

   return socket;
};

/**
 * Socket.io 연결
 */
export const connectSocket = () => {
   if (!socket) {
      initSocket();
   }
   if (!socket.connected) {
      socket.connect();
   }
};

/**
 * Socket.io 연결 해제
 */
export const disconnectSocket = () => {
   if (socket && socket.connected) {
      socket.disconnect();
      console.log('Socket disconnected manually');
   }
};

/**
 * Socket 인스턴스 가져오기
 * @returns {Socket|null} socket 인스턴스
 */
export const getSocket = () => {
   return socket;
};

/**
 * 이벤트 리스너 등록
 * @param {string} event - 이벤트 이름
 * @param {Function} callback - 콜백 함수
 */
export const onSocketEvent = (event, callback) => {
   if (socket) {
      socket.on(event, callback);
   } else {
      console.warn('Socket is not initialized. Call initSocket() first.');
   }
};

/**
 * 이벤트 리스너 제거
 * @param {string} event - 이벤트 이름
 * @param {Function} callback - 콜백 함수 (선택)
 */
export const offSocketEvent = (event, callback) => {
   if (socket) {
      if (callback) {
         socket.off(event, callback);
      } else {
         socket.off(event);
      }
   }
};

/**
 * 서버로 이벤트 전송
 * @param {string} event - 이벤트 이름
 * @param {*} data - 전송할 데이터
 */
export const emitSocketEvent = (event, data) => {
   if (socket && socket.connected) {
      socket.emit(event, data);
   } else {
      console.warn('Socket is not connected. Cannot emit event:', event);
   }
};

/**
 * 서버로 이벤트 전송 및 응답 대기 (Promise 기반)
 * @param {string} event - 이벤트 이름
 * @param {*} data - 전송할 데이터
 * @param {number} timeout - 타임아웃 시간 (ms)
 * @returns {Promise} 응답 데이터
 */
export const emitSocketEventWithAck = (event, data, timeout = 5000) => {
   return new Promise((resolve, reject) => {
      if (!socket || !socket.connected) {
         reject(new Error('Socket is not connected'));
         return;
      }

      const timer = setTimeout(() => {
         reject(new Error(`Socket event "${event}" timeout`));
      }, timeout);

      socket.emit(event, data, response => {
         clearTimeout(timer);
         resolve(response);
      });
   });
};

export default {
   initSocket,
   connectSocket,
   disconnectSocket,
   getSocket,
   onSocketEvent,
   offSocketEvent,
   emitSocketEvent,
   emitSocketEventWithAck,
};
