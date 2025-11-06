import { useEffect, useCallback, useRef } from 'react';
import { getSocket, emitCanvasDraw, emitCanvasErase } from '../socket/client';

export const useCanvasSocket = (canvasId, myUserId, userName, onCanvasUpdate, currentLayerId) => {
   // 마지막으로 전송한 데이터를 저장하여 필터링
   const lastSentDataRef = useRef(null);
   // onCanvasUpdate를 useRef로 저장하여 무한 렌더링 방지
   const onCanvasUpdateRef = useRef(onCanvasUpdate);
   onCanvasUpdateRef.current = onCanvasUpdate;
   // 실시간 그리기 전송 함수
   const sendCanvasUpdate = useCallback((shapesData) => {
      if (!canvasId || !Array.isArray(shapesData)) return;
      
      // 백엔드가 기대하는 개별 객체 형식으로 변환
      // 가장 최근에 추가된 shape만 전송 (증분 업데이트)
      const latestShape = shapesData[shapesData.length - 1];
      if (!latestShape) return;
      
      // 객체 타입 확인
      const objectType = latestShape.type?.toUpperCase() === 'LINE' ? 'PEN' : 
                        latestShape.type?.toUpperCase() === 'RECT' ? 'RECTANGLE' : 
                        latestShape.type?.toUpperCase() || 'PEN';
      
      // points 배열을 [{x, y}, {x, y}] 형식으로 변환 (PEN인 경우에만)
      let formattedPoints = null;
      if (objectType === 'PEN' && latestShape.points && Array.isArray(latestShape.points)) {
         formattedPoints = [];
         for (let i = 0; i < latestShape.points.length; i += 2) {
            formattedPoints.push({
               x: latestShape.points[i] || 0,
               y: latestShape.points[i + 1] || 0
            });
         }
      }
      
      const canvasData = {
         canvas_id: parseInt(canvasId), // 캔버스 ID (필수)
         layer_id: currentLayerId || 1, // 레이어 ID (필수)
         object_type: objectType, // "PEN", "RECTANGLE", "CIRCLE"
         x: objectType === 'PEN' ? null : (latestShape.x || 0), // PEN 타입은 null
         y: objectType === 'PEN' ? null : (latestShape.y || 0), // PEN 타입은 null
         points: formattedPoints, // PEN 타입 필수, 다른 타입은 null
         stroke: latestShape.stroke || '#000000', // 선 색상
         fill: latestShape.fill || null, // CIRCLE/RECTANGLE 선택
         radius: objectType === 'CIRCLE' ? (latestShape.radius || null) : null, // CIRCLE
         width: objectType === 'RECTANGLE' ? (latestShape.width || null) : null, // RECTANGLE
         height: objectType === 'RECTANGLE' ? (latestShape.height || null) : null, // RECTANGLE
         z_index: shapesData.length - 1 // 레이어 순서
      };
      
      console.log('🎨 캔버스 업데이트 전송:', { room: String(canvasId), canvasData });
      
      // 마지막으로 전송한 데이터 저장
      lastSentDataRef.current = canvasData;
      
      emitCanvasDraw(String(canvasId), canvasData);
   }, [canvasId, currentLayerId]);

   // 캔버스 지우개 전송 함수
   const sendCanvasErase = useCallback((eraseData) => {
      if (!canvasId || !eraseData) return;
      
      const data = {
         canvas_id: parseInt(canvasId),
         layer_id: currentLayerId || 1, // 동적 레이어 ID 사용
         object_ids: eraseData.objectIds || [],
         user_id: myUserId,
         timestamp: new Date().toISOString()
      };
      
      console.log('🗑️ 캔버스 지우기 전송:', { room: String(canvasId), eraseData: data });
      emitCanvasErase(String(canvasId), data);
   }, [canvasId, myUserId, currentLayerId]);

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
         // 마지막으로 전송한 데이터와 비교하여 필터링
         if (lastSentDataRef.current && data) {
            const isSameData = 
               data.canvas_id === lastSentDataRef.current.canvas_id &&
               data.layer_id === lastSentDataRef.current.layer_id &&
               data.object_type === lastSentDataRef.current.object_type &&
               data.x === lastSentDataRef.current.x &&
               data.y === lastSentDataRef.current.y &&
               data.z_index === lastSentDataRef.current.z_index;
            
            if (isSameData) {
               console.log('⏭️ 자신이 보낸 데이터는 무시 (데이터 비교)');
               return;
            }
         }
         
         // 외부에서 전달받은 핸들러 호출
         if (onCanvasUpdateRef.current) {
            onCanvasUpdateRef.current(data);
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
   }, [canvasId, myUserId, userName]);

   return { sendCanvasUpdate, sendCanvasErase };
};
