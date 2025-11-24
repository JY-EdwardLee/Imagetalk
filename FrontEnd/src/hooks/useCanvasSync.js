import { useCallback, useEffect, useRef } from 'react';
import { useCanvasSocket } from './useCanvasSocket';

export default function useCanvasSync({
   canvasId,
   myUserId,
   me,
   currentLayerId,
   shapes,
   setShapes,
   commentThreads,
   addCommentThread,
   addComment,
   deleteCommentThread,
   deleteComment,
   updateThreadPosition,
   setActiveThreadId,
   updateComment,
}) {
   const shapesRef = useRef(shapes);
   const threadsRef = useRef(commentThreads);

   useEffect(() => {
      shapesRef.current = shapes;
   }, [shapes]);

   useEffect(() => {
      threadsRef.current = commentThreads;
   }, [commentThreads]);

   const handleCanvasUpdateInner = useCallback(
      data => {
         if (Array.isArray(data)) {
            data.forEach(item => handleCanvasUpdateInner(item));
            return;
         }

         if (data && data.action) {
            if (
               (data.action === 'erase' || data.action === 'delete') &&
               (data.object_id || data.canvas_layer_object_id)
            ) {
               const oid = data.object_id ?? data.canvas_layer_object_id;
               if (oid != null) {
                  const nextShapes = (shapesRef.current || []).filter(sh => sh.object_id !== oid);
                  setShapes(nextShapes);
                  return;
               }
            }

            const threads = threadsRef.current || [];

            switch (data.action) {
               case 'comment_create': {
                  if (data.layer_comment_id && data.content) {
                     const realThreadId = `comment_${data.layer_comment_id}`;
                     const existingThread = threads.find(t => t.layer_comment_id === data.layer_comment_id);
                     if (!existingThread) {
                        const pendingList = threads.filter(t => t.layer_comment_id == null);
                        let tempThread = null;
                        if (pendingList.length) {
                           const candidates = pendingList
                              .map(t => ({
                                 t,
                                 dx: Math.abs((t.x ?? 0) - (data.x ?? 0)),
                                 dy: Math.abs((t.y ?? 0) - (data.y ?? 0)),
                              }))
                              .filter(o => o.dx + o.dy < 120)
                              .sort((a, b) => a.dx + a.dy - (b.dx + b.dy));
                           tempThread = candidates[0]?.t || pendingList[0] || null;
                        }
                        const creatorId =
                           typeof data.creator_id !== 'undefined' && data.creator_id !== null
                              ? data.creator_id
                              : data.user_id;
                        const baseComment = {
                           id: `thread_${data.thread_id}`,
                           content: data.content,
                           author: data.nickname || (creatorId === myUserId ? me?.name || '나' : '상대방'),
                           timestamp: data.timestamp || new Date().toISOString(),
                           thread_id: data.thread_id,
                           creator_id: creatorId,
                           profile_image: data.profile_image,
                           nickname: data.nickname,
                        };
                        if (tempThread) {
                           const updatedThread = {
                              ...tempThread,
                              layer_comment_id: data.layer_comment_id,
                              comments: [baseComment],
                              creator_id: data.creator_id,
                              profile_image: data.profile_image,
                              nickname: data.nickname,
                           };
                           deleteCommentThread(tempThread.id);
                           addCommentThread(updatedThread);
                           if (tempThread.id) {
                              setActiveThreadId(tempThread.id);
                           }
                        } else {
                           addCommentThread({
                              id: realThreadId,
                              x: data.x,
                              y: data.y,
                              comments: [baseComment],
                              layer_comment_id: data.layer_comment_id,
                              creator_id: data.creator_id,
                              profile_image: data.profile_image,
                              nickname: data.nickname,
                           });
                        }
                     }
                  }
                  break;
               }
               case 'comment_add_thread': {
                  if (data.layer_comment_id && data.thread_id && data.content) {
                     const threads = threadsRef.current || [];
                     const creatorId =
                        typeof data.creator_id !== 'undefined' && data.creator_id !== null
                           ? data.creator_id
                           : data.user_id;
                     threads
                        .filter(t => t.layer_comment_id === data.layer_comment_id)
                        .forEach(thread => {
                           const newComment = {
                              id: `thread_${data.thread_id}`,
                              content: data.content,
                              author: data.nickname || (creatorId === myUserId ? me?.name || '나' : '상대방'),
                              timestamp: data.timestamp || new Date().toISOString(),
                              thread_id: data.thread_id,
                              creator_id: creatorId,
                              profile_image: data.profile_image,
                              nickname: data.nickname,
                           };
                           addComment(thread.id, newComment);
                        });
                  }
                  break;
               }
               case 'comment_delete': {
                  if (data.layer_comment_id) {
                     (threadsRef.current || [])
                        .filter(t => t.layer_comment_id === data.layer_comment_id)
                        .forEach(thread => deleteCommentThread(thread.id));
                  }
                  break;
               }
               case 'comment_thread_delete': {
                  if (data.layer_comment_id && data.thread_id) {
                     (threadsRef.current || [])
                        .filter(t => t.layer_comment_id === data.layer_comment_id)
                        .forEach(thread => {
                           const comment = thread.comments.find(c => c.thread_id === data.thread_id);
                           if (comment) {
                              deleteComment(thread.id, comment.id);
                           }
                        });
                  }
                  break;
               }
               case 'comment_thread_update': {
                  if (data.layer_comment_id && data.thread_id && typeof data.new_content === 'string') {
                     (threadsRef.current || [])
                        .filter(t => t.layer_comment_id === data.layer_comment_id)
                        .forEach(thread => {
                           const comment = (thread.comments || []).find(c => c.thread_id === data.thread_id);
                           if (comment) {
                              updateComment(thread.id, comment.id, data.new_content, data.timestamp);
                           }
                        });
                  }
                  break;
               }
               case 'comment_move': {
                  if (data.layer_comment_id && typeof data.new_x === 'number' && typeof data.new_y === 'number') {
                     (threadsRef.current || [])
                        .filter(t => t.layer_comment_id === data.layer_comment_id)
                        .forEach(thread => updateThreadPosition(thread.id, data.new_x, data.new_y));
                  }
                  break;
               }
               default:
                  break;
            }
         }

         if (data && data.object_type) {
            const lower = String(data.object_type || '').toLowerCase();
            const isLine = lower === 'pen' || lower === 'line';
            const type = isLine ? 'line' : lower === 'rectangle' ? 'rect' : lower === 'circle' ? 'circle' : lower;
            let processedPoints = [];
            if (Array.isArray(data.points)) {
               processedPoints =
                  data.points.length > 0 && typeof data.points[0] === 'object'
                     ? data.points.flatMap(p => [Number(p.x || 0), Number(p.y || 0)])
                     : data.points.map(Number);
            }
            const newShape = {
               id: `${type}_${data.canvas_layer_object_id || data.object_id || Date.now()}`,
               type,
               x: Number(data.x) || 0,
               y: Number(data.y) || 0,
               points: processedPoints,
               stroke: data.stroke || '#000000',
               strokeWidth: 4,
               tension: 0,
               lineCap: 'round',
               lineJoin: 'round',
               globalCompositeOperation: 'source-over',
               radius: Number(data.radius) || 0,
               width: Number(data.width) || 0,
               height: Number(data.height) || 0,
               object_id: data.canvas_layer_object_id || data.object_id,
               layerId: typeof data.layer_id !== 'undefined' ? data.layer_id : data.canvas_layer_id,
            };
            const nextShapes = [...(shapesRef.current || []), newShape];
            setShapes(nextShapes);
            return;
         }

         if (data && data.action === 'object_move' && typeof data.object_id !== 'undefined') {
            const { object_id, new_x, new_y, new_points } = data;
            const nextShapes = (shapesRef.current || []).map(sh =>
               sh.object_id === object_id
                  ? {
                       ...sh,
                       x: typeof new_x === 'number' ? new_x : sh.x,
                       y: typeof new_y === 'number' ? new_y : sh.y,
                       points: Array.isArray(new_points)
                          ? new_points.length > 0 && typeof new_points[0] === 'object'
                             ? new_points.flatMap(p => [Number(p.x || 0), Number(p.y || 0)])
                             : new_points.map(Number)
                          : sh.points,
                    }
                  : sh,
            );
            setShapes(nextShapes);
         }
      },
      [
         addComment,
         addCommentThread,
         deleteComment,
         deleteCommentThread,
         me,
         myUserId,
         setActiveThreadId,
         setShapes,
         updateThreadPosition,
         updateComment,
      ],
   );

   const handleCanvasUpdateInnerRef = useRef(handleCanvasUpdateInner);
   useEffect(() => {
      handleCanvasUpdateInnerRef.current = handleCanvasUpdateInner;
   }, [handleCanvasUpdateInner]);

   const handleCanvasUpdate = useCallback(data => {
      handleCanvasUpdateInnerRef.current?.(data);
   }, []);

   const socketApi = useCanvasSocket(canvasId, myUserId, me?.name, handleCanvasUpdate, currentLayerId);

   return socketApi;
}
