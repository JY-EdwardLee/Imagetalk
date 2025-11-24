import { useEffect, useCallback, useRef } from 'react';
import {
   getSocket,
   emitCanvasDraw,
   emitCanvasErase,
   emitCanvasCommentCreate,
   emitCanvasCommentAdd,
   emitCanvasCommentDelete,
   emitCanvasCommentThreadDelete,
   emitCanvasObjectMove,
   emitCanvasCommentMove,
   emitCanvasCommentThreadUpdate,
} from '../socket/client';

export const useCanvasSocket = (canvasId, myUserId, userName, onCanvasUpdate, currentLayerId) => {
   // 마지막으로 전송한 타임스탬프를 저장하여 필터링
   const lastSentTimeRef = useRef(0);
   // onCanvasUpdate를 useRef로 저장하여 무한 렌더링 방지
   const onCanvasUpdateRef = useRef(onCanvasUpdate);
   onCanvasUpdateRef.current = onCanvasUpdate;
   // 실시간 그리기 전송 함수
   const sendCanvasUpdate = useCallback(
      shapesData => {
         if (!canvasId || !Array.isArray(shapesData)) return;

         // 백엔드가 기대하는 개별 객체 형식으로 변환
         // 가장 최근에 추가된 shape만 전송 (증분 업데이트)
         const latestShape = shapesData[shapesData.length - 1];
         if (!latestShape) return;

         // 객체 타입 확인
         const objectType =
            latestShape.type?.toUpperCase() === 'LINE'
               ? 'PEN'
               : latestShape.type?.toUpperCase() === 'RECT'
                 ? 'RECTANGLE'
                 : latestShape.type?.toUpperCase() || 'PEN';

         // points 배열을 [{x, y}, {x, y}] 형식으로 변환 (PEN인 경우에만)
         let formattedPoints = null;
         if (objectType === 'PEN' && latestShape.points && Array.isArray(latestShape.points)) {
            formattedPoints = [];
            for (let i = 0; i < latestShape.points.length; i += 2) {
               formattedPoints.push({
                  x: latestShape.points[i] || 0,
                  y: latestShape.points[i + 1] || 0,
               });
            }
         }

         const canvasData = {
            canvas_id: parseInt(canvasId), // 캔버스 ID (필수)
            layer_id: currentLayerId || 1, // 레이어 ID (필수)
            object_type: objectType, // "PEN", "RECTANGLE", "CIRCLE"
            x: objectType === 'PEN' ? null : latestShape.x || 0, // PEN 타입은 null
            y: objectType === 'PEN' ? null : latestShape.y || 0, // PEN 타입은 null
            points: formattedPoints, // PEN 타입 필수, 다른 타입은 null
            stroke: latestShape.stroke || '#000000', // 선 색상
            fill: latestShape.fill || null, // CIRCLE/RECTANGLE 선택
            radius: objectType === 'CIRCLE' ? latestShape.radius || null : null, // CIRCLE
            width: objectType === 'RECTANGLE' ? latestShape.width || null : null, // RECTANGLE
            height: objectType === 'RECTANGLE' ? latestShape.height || null : null, // RECTANGLE
            z_index: shapesData.length - 1, // 레이어 순서
         };

         console.log('전송되는 레이어 ID:', currentLayerId, '→', canvasData.layer_id);

         // 전송 시간 기록
         lastSentTimeRef.current = Date.now();

         emitCanvasDraw(String(canvasId), canvasData);
      },
      [canvasId, currentLayerId],
   );

   // 캔버스 지우개 전송 함수
   const sendCanvasErase = useCallback(
      eraseData => {
         if (!canvasId || !eraseData) return;

         // frontend ID에서 실제 canvas_layer_object_id 추출
         const objectIds = eraseData.objectIds || [];
         // 첫 번째 객체만 삭제 (단일 객체 삭제)
         const canvasLayerObjectId = objectIds.length > 0 ? objectIds[0] : null;

         if (!canvasLayerObjectId) {
            console.warn('삭제할 객체 ID가 없습니다.');
            return;
         }

         // 'circle_26046' 형식에서 숫자 부분 추출
         const parts = canvasLayerObjectId.split('_');
         const objectId = parseInt(parts[parts.length - 1]) || canvasLayerObjectId;

         const data = {
            canvas_id: parseInt(canvasId),
            layer_id: currentLayerId || 1, // 동적 레이어 ID 사용
            object_id: objectId, // 단일 객체 ID (숫자)
         };

         console.log('지우개 데이터 전송:', {
            originalId: canvasLayerObjectId,
            convertedId: objectId,
            data,
         });

         emitCanvasErase(String(canvasId), data);
      },
      [canvasId, currentLayerId],
   );

   // 말풍선 생성 함수 (첫 댓글 포함)
   const sendCanvasCommentCreate = useCallback(
      commentData => {
         if (!canvasId || !commentData) return Promise.resolve(null);

         const request_id = `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
         const data = {
            canvas_id: parseInt(canvasId),
            layer_id: currentLayerId || 1,
            x: commentData.x,
            y: commentData.y,
            content: commentData.content,
            request_id,
         };

         console.log('말풍선 생성 데이터 전송:', data);
         return new Promise(resolve => {
            try {
               emitCanvasCommentCreate(String(canvasId), data, ack => {
                  console.log('말풍선 생성 ACK 수신:', ack);
                  resolve(ack || null);
               });
            } catch (e) {
               console.error('canvas_comment_create emit 실패:', e);
               resolve(null);
            }
         });
      },
      [canvasId, currentLayerId],
   );

   // 기존 말풍선에 댓글 추가 함수
   const sendCanvasCommentAdd = useCallback(
      threadData => {
         if (!canvasId || !threadData) return Promise.resolve(null);

         const request_id = `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
         const data = {
            layer_comment_id: threadData.layer_comment_id,
            content: threadData.content,
            request_id,
         };

         console.log('댓글 추가 데이터 전송:', data);
         return new Promise(resolve => {
            try {
               emitCanvasCommentAdd(String(canvasId), data, ack => {
                  console.log('댓글 추가 ACK 수신:', ack);
                  resolve(ack || null);
               });
            } catch (e) {
               console.error('canvas_comment_add emit 실패:', e);
               resolve(null);
            }
         });
      },
      [canvasId],
   );

   // 캔버스 객체 이동 전송
   const sendCanvasObjectMove = useCallback(
      move => {
         if (!canvasId || !move) return;
         const data = {
            canvas_id: parseInt(canvasId),
            layer_id: currentLayerId || 1,
            object_id: move.object_id,
            new_x: move.new_x,
            new_y: move.new_y,
            new_points: move.new_points || null,
         };
         console.log('객체 이동 전송:', data);
         emitCanvasObjectMove(String(canvasId), data);
      },
      [canvasId, currentLayerId],
   );

   // 캔버스 말풍선 이동 전송
   const sendCanvasCommentMove = useCallback(
      move => {
         if (!canvasId || !move) return;
         const data = {
            canvas_id: parseInt(canvasId),
            layer_id: currentLayerId || 1,
            layer_comment_id: move.layer_comment_id,
            new_x: move.new_x,
            new_y: move.new_y,
         };
         console.log('말풍선 이동 전송:', data);
         emitCanvasCommentMove(String(canvasId), data);
      },
      [canvasId, currentLayerId],
   );

   // 말풍선 삭제 함수
   const sendCanvasCommentDelete = useCallback(
      commentData => {
         if (!canvasId || !commentData) return;

         const data = {
            delete_data: {
               layer_comment_id: commentData.layer_comment_id,
            },
         };

         emitCanvasCommentDelete(String(canvasId), data.delete_data);
      },
      [canvasId],
   );

   // 말풍선 댓글 삭제 함수
   const sendCanvasCommentThreadDelete = useCallback(
      threadData => {
         if (!canvasId || !threadData) return;

         const data = {
            delete_data: {
               layer_comment_id: threadData.layer_comment_id,
               thread_id: threadData.thread_id,
            },
         };

         emitCanvasCommentThreadDelete(String(canvasId), data.delete_data);
      },
      [canvasId],
   );

   // 말풍선 댓글 수정 함수
   const sendCanvasCommentThreadUpdate = useCallback(
      threadData => {
         if (!canvasId || !threadData) return;

         const data = {
            update_data: {
               layer_comment_id: threadData.layer_comment_id,
               thread_id: threadData.thread_id,
               new_content: threadData.new_content,
            },
         };

         emitCanvasCommentThreadUpdate(String(canvasId), data.update_data);
      },
      [canvasId],
   );

   // WebSocket 연결 for Canvas
   useEffect(() => {
      const socket = getSocket();
      if (!socket || !canvasId) return;

      const room = String(canvasId);
      const userInfo = {
         user_id: myUserId,
         name: userName,
      };

      // 캔버스 업데이트 이벤트 수신
      const handleCanvasUpdate = data => {
         // 배열 스냅샷 payload는 에코 필터 없이 즉시 통과
         if (Array.isArray(data)) {
            if (onCanvasUpdateRef.current) onCanvasUpdateRef.current(data);
            return;
         }

         // 댓글/객체 액션 또는 생성 payload는 즉시 반영 (시간 필터링 제외)
         const isCommentAction = !!(data?.action && data.action.includes('comment'));
         const isObjectAction = !!(
            data?.action &&
            (data.action.includes('object') ||
               data.action.includes('erase') ||
               data.action.includes('delete') ||
               data.action.includes('move') ||
               data.action.includes('create'))
         );
         const isCreatePayload = !!(data && data.object_type);
         const hasServerIds = !!(data && (data.canvas_layer_object_id || data.object_id));

         if (!(isCommentAction || isObjectAction || isCreatePayload || hasServerIds)) {
            const currentTime = Date.now();
            const timeDiff = currentTime - lastSentTimeRef.current;
            if (timeDiff < 100) return;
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
         socket.off('canvas_update', handleCanvasUpdate);
         if (socket.connected) {
            socket.emit('leave_room', { room });
         }
      };
   }, [canvasId, myUserId, userName]);

   return {
      sendCanvasUpdate,
      sendCanvasErase,
      sendCanvasCommentCreate,
      sendCanvasCommentAdd,
      sendCanvasCommentDelete,
      sendCanvasCommentThreadDelete,
      sendCanvasObjectMove,
      sendCanvasCommentMove,
      sendCanvasCommentThreadUpdate,
   };
};
