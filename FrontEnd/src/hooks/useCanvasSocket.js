import { useEffect, useCallback } from 'react';
import { getSocket, emitCanvasDraw, emitCanvasErase } from '../socket/client';

export const useCanvasSocket = (canvasId, myUserId, userName, onCanvasUpdate) => {
   // 실시간 그리기 전송 함수
   const sendCanvasUpdate = useCallback((shapesData) => {
      if (!canvasId || !Array.isArray(shapesData)) return;
      
      // 백엔드가 기대하는 개별 객체 형식으로 변환
      // 가장 최근에 추가된 shape만 전송 (증분 업데이트)
      const latestShape = shapesData[shapesData.length - 1];
      if (!latestShape) return;
      
      const canvasData = {
         canvas_id: parseInt(canvasId),
         layer_id: 1, // TODO: 실제 레이어 ID로 변경
         object_type: latestShape.type?.toUpperCase() === 'LINE' ? 'PEN' : 
                      latestShape.type?.toUpperCase() === 'RECT' ? 'RECTANGLE' : 
                      latestShape.type?.toUpperCase() || 'PEN',
         x: latestShape.x || 0,
         y: latestShape.y || 0,
         points: latestShape.points || [],
         fill: latestShape.fill || null,
         stroke: latestShape.stroke || '#ff0000',
         radius: latestShape.radius || null,
         width: latestShape.width || null,
         height: latestShape.height || null,
         z_index: shapesData.length - 1,
         user_id: myUserId,
         timestamp: new Date().toISOString()
      };
      
      console.log('🎨 캔버스 업데이트 전송:', { room: String(canvasId), canvasData });
      emitCanvasDraw(String(canvasId), canvasData);
   }, [canvasId, myUserId]);

   // 캔버스 지우개 전송 함수
   const sendCanvasErase = useCallback((eraseData) => {
      if (!canvasId || !eraseData) return;
      
      const data = {
         canvas_id: parseInt(canvasId),
         layer_id: eraseData.layerId || 1,
         object_ids: eraseData.objectIds || [],
         user_id: myUserId,
         timestamp: new Date().toISOString()
      };
      
      console.log('🗑️ 캔버스 지우기 전송:', { room: String(canvasId), eraseData: data });
      emitCanvasErase(String(canvasId), data);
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
         console.log('🔍 myUserId:', myUserId, 'data.user_id:', data?.user_id);
         
         // 자신이 보낸 메시지는 무시 (무한 루프 방지)
         if (data && data.user_id === myUserId) {
            console.log('⏭️ 자신이 보낸 데이터는 무시');
            return;
         }
         
         console.log('📞 onCanvasUpdate 호출 시도:', typeof onCanvasUpdate);
         // 외부에서 전달받은 핸들러 호출
         if (onCanvasUpdate) {
            console.log('✅ onCanvasUpdate 실행');
            onCanvasUpdate(data);
         } else {
            console.log('❌ onCanvasUpdate가 없음');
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

   return { sendCanvasUpdate, sendCanvasErase };
};
