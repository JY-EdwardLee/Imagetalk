import { useEffect, useCallback } from 'react';
import { getSocket, emitCanvasDraw } from '../socket/client';

export const useCanvasSocket = (canvasId, myUserId, userName, onCanvasUpdate) => {
   // 실시간 그리기 전송 함수
   const sendCanvasUpdate = useCallback((shapesData) => {
      if (!canvasId) return;
      
      const canvasData = {
         shapes: shapesData,
         user_id: myUserId,
         timestamp: new Date().toISOString()
      };
      
      console.log('🎨 캔버스 업데이트 전송:', { room: String(canvasId), canvasData });
      emitCanvasDraw(String(canvasId), canvasData);
   }, [canvasId, myUserId]);

   // WebSocket 연결 for Canvas
   useEffect(() => {
      const socket = getSocket();
      if (!socket || !canvasId) return;

      const room = String(canvasId);
      const userInfo = {
         user_id: myUserId,
         name: userName,
      };

      console.log('[canvas] join room', { room, userInfo, connected: socket.connected });
      
      // 캔버스 업데이트 이벤트 수신
      const handleCanvasUpdate = (data) => {
         console.log('🎨 캔버스 업데이트 수신:', data);
         
         // 자신이 보낸 메시지는 무시 (무한 루프 방지)
         if (data && data.canvas_data && data.canvas_data.user_id === myUserId) {
            console.log('⏭️ 자신이 보낸 데이터는 무시');
            return;
         }
         
         // 외부에서 전달받은 핸들러 호출
         if (onCanvasUpdate) {
            onCanvasUpdate(data);
         }
      };

      socket.on('canvas_update', handleCanvasUpdate);

      // 방 참여
      if (socket.connected) {
         socket.emit('join_room', { room, user_info: userInfo });
      } else {
         socket.on('connect', () => {
            socket.emit('join_room', { room, user_info: userInfo });
         });
      }

      return () => {
         console.log('[canvas] leave room', room);
         socket.off('canvas_update', handleCanvasUpdate);
         if (socket.connected) {
            socket.emit('leave_room', { room });
         }
      };
   }, [canvasId, myUserId, userName, onCanvasUpdate]);

   return { sendCanvasUpdate };
};
