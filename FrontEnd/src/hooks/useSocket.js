import { useEffect, useRef, useCallback } from 'react';
import {
   initSocket,
   connectSocket,
   disconnectSocket,
   getSocket,
   onSocketEvent,
   offSocketEvent,
   emitSocketEvent,
   emitSocketEventWithAck,
} from '../utils/socket';

/**
 * Socket.io를 사용하는 React 커스텀 훅
 * @param {Object} options - 옵션
 * @param {boolean} options.autoConnect - 자동 연결 여부 (기본: true)
 * @param {boolean} options.autoDisconnect - 언마운트 시 자동 연결 해제 여부 (기본: true)
 * @returns {Object} socket 관련 함수들
 */
export const useSocket = (options = {}) => {
   const { autoConnect = true, autoDisconnect = true } = options;
   const socketRef = useRef(null);

   useEffect(() => {
      // Socket 초기화
      socketRef.current = initSocket();

      // 자동 연결
      if (autoConnect) {
         connectSocket();
      }

      // 클린업: 자동 연결 해제
      return () => {
         if (autoDisconnect) {
            disconnectSocket();
         }
      };
   }, [autoConnect, autoDisconnect]);

   // Socket 인스턴스 가져오기
   const socket = useCallback(() => {
      return getSocket();
   }, []);

   // 이벤트 전송
   const emit = useCallback((event, data) => {
      emitSocketEvent(event, data);
   }, []);

   // 이벤트 전송 및 응답 대기
   const emitWithAck = useCallback((event, data, timeout) => {
      return emitSocketEventWithAck(event, data, timeout);
   }, []);

   // 연결
   const connect = useCallback(() => {
      connectSocket();
   }, []);

   // 연결 해제
   const disconnect = useCallback(() => {
      disconnectSocket();
   }, []);

   return {
      socket,
      emit,
      emitWithAck,
      connect,
      disconnect,
   };
};

/**
 * Socket.io 이벤트 리스너를 등록하는 React 커스텀 훅
 * @param {string} event - 이벤트 이름
 * @param {Function} callback - 콜백 함수
 * @param {Array} dependencies - useEffect 의존성 배열
 */
export const useSocketEvent = (event, callback, dependencies = []) => {
   const callbackRef = useRef(callback);

   // 최신 콜백 함수 유지
   useEffect(() => {
      callbackRef.current = callback;
   }, [callback]);

   useEffect(() => {
      const handler = (...args) => {
         callbackRef.current(...args);
      };

      // 이벤트 리스너 등록
      onSocketEvent(event, handler);

      // 클린업: 이벤트 리스너 제거
      return () => {
         offSocketEvent(event, handler);
      };
   }, [event, ...dependencies]);
};

/**
 * 여러 Socket.io 이벤트 리스너를 등록하는 React 커스텀 훅
 * @param {Object} events - 이벤트 이름과 콜백 함수의 매핑 객체
 * @param {Array} dependencies - useEffect 의존성 배열
 */
export const useSocketEvents = (events, dependencies = []) => {
   const eventsRef = useRef(events);

   // 최신 이벤트 핸들러 유지
   useEffect(() => {
      eventsRef.current = events;
   }, [events]);

   useEffect(() => {
      const handlers = {};

      // 모든 이벤트 리스너 등록
      Object.entries(eventsRef.current).forEach(([event, callback]) => {
         const handler = (...args) => {
            callback(...args);
         };
         handlers[event] = handler;
         onSocketEvent(event, handler);
      });

      // 클린업: 모든 이벤트 리스너 제거
      return () => {
         Object.entries(handlers).forEach(([event, handler]) => {
            offSocketEvent(event, handler);
         });
      };
   }, [...dependencies]);
};

export default useSocket;
