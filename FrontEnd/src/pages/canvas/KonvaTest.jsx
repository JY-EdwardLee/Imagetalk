import React, { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Stage, Layer, Group, Image as KonvaImage, Line, Rect, Circle, Transformer, Path } from 'react-konva';
import DrawingToolbar from './DrawingToolbar.jsx';
import CommentPanel from './CommentPanel.jsx';
import InlineCommentInput from './InlineCommentInput.jsx';
import LayerPanel from './LayerPanel.jsx';
import useDrawingStore from '../../store/drawingStore.js';
import { useUserStore } from '../../store/userStore';
import { useCanvasSocket } from '../../hooks/useCanvasSocket';
import { useContainerSize } from '../../hooks/useContainerSize';
import { useHTMLImage } from '../../hooks/useHTMLImage';
import { useCanvasData } from '../../hooks/useCanvasData';
import { normalizeRect } from '../../utils/canvasUtils';

export default function KonvaTest() {
   const { canvasId } = useParams();
   const navigate = useNavigate();
   const { me } = useUserStore();
   const myUserId = me?.user_id || 1;
   const { containerRef, width, height } = useContainerSize();
   const canvasImageUrl = useDrawingStore(state => state.canvasImageUrl);
   const [isLoading, setIsLoading] = useState(true);
   const [error, setError] = useState(null);

   // canvasId가 있으면 API에서 가져온 이미지 사용, 없으면 테스트 이미지 사용
   const imageUrl = canvasId && canvasImageUrl ? canvasImageUrl : null;
   const image = useHTMLImage(imageUrl);

   // High-contrast SVG cursor data URIs for visibility on dark/light backgrounds
   const penCursorSvg =
      "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'><path d='M2 22 L10 20 L22 8 L16 2 L4 14 L2 22 Z' fill='white' stroke='black' stroke-width='1.5' stroke-linejoin='round'/><circle cx='3' cy='21' r='1.2' fill='black'/></svg>";
   const eraserCursorSvg =
      "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'><path d='M4 16 L10 22 L20 12 L14 6 Z' fill='white' stroke='black' stroke-width='1.5' stroke-linejoin='round'/></svg>";
   const rectCursorSvg =
      "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'><rect x='3' y='3' width='18' height='18' fill='white' fill-opacity='0.6' stroke='black' stroke-width='1.5'/></svg>";
   const circleCursorSvg =
      "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'><circle cx='12' cy='12' r='8' fill='white' fill-opacity='0.6' stroke='black' stroke-width='1.5'/></svg>";

   const stageRef = useRef(null);
   const transformerRef = useRef(null);
   const [selectedId, setSelectedId] = useState(null);
   const [isPanning, setIsPanning] = useState(false);
   const [panStart, setPanStart] = useState({ x: 0, y: 0 });

   // Zustand store - state
   const tool = useDrawingStore(state => state.tool);
   const strokeColor = useDrawingStore(state => state.strokeColor);
   const strokeWidth = useDrawingStore(state => state.strokeWidth);
   const isDrawing = useDrawingStore(state => state.isDrawing);
   const shapes = useDrawingStore(state => state.shapes);
   const draftShape = useDrawingStore(state => state.draftShape);
   const canvasScale = useDrawingStore(state => state.canvasScale);
   const canvasX = useDrawingStore(state => state.canvasX);
   const canvasY = useDrawingStore(state => state.canvasY);
   const commentThreads = useDrawingStore(state => state.commentThreads);
   const activeThreadId = useDrawingStore(state => state.activeThreadId);
   const inlineInputThreadId = useDrawingStore(state => state.inlineInputThreadId);

   const CANVAS_W = 1024;
   const CANVAS_H = 768;
   const scale = Math.min(width / CANVAS_W || 1, height / CANVAS_H || 1) || 1;
   const offsetX = (width - CANVAS_W * scale) / 2;
   const offsetY = (height - CANVAS_H * scale) / 2;

   // ★ NEW: 이미지가 캔버스 안에 들어가도록 맞춘 "기본 배치 스케일"
   const imgFitScale = useMemo(() => {
      if (!image) return 1;
      return Math.min(CANVAS_W / image.width, CANVAS_H / image.height);
   }, [image]);

   // ★ NEW: 기본 배치 상태에서 화면에 그려지는 이미지 크기
   const baseDisplayW = useMemo(() => (image ? image.width * imgFitScale : 0), [image, imgFitScale]);
   const baseDisplayH = useMemo(() => (image ? image.height * imgFitScale : 0), [image, imgFitScale]);

   // ★ NEW: 원본 픽셀과 디스플레이 DPR을 고려한 최대 줌 배율
   const MAX_CANVAS_SCALE = useMemo(() => {
      if (!image || baseDisplayW === 0 || baseDisplayH === 0) return 3; // fallback
      const dpr = window.devicePixelRatio || 1;
      const maxScaleW = (image.width * dpr) / baseDisplayW;
      const maxScaleH = (image.height * dpr) / baseDisplayH;
      // 최소 1배, 최대값은 두 축 중 작은 값으로 제한
      return Math.max(1, Math.min(maxScaleW, maxScaleH));
   }, [image, baseDisplayW, baseDisplayH]);

   // Zustand store - actions
   const setTool = useDrawingStore(state => state.setTool);
   const setStrokeColor = useDrawingStore(state => state.setStrokeColor);
   const setIsDrawing = useDrawingStore(state => state.setIsDrawing);
   const setShapes = useDrawingStore(state => state.setShapes);
   const setDraftShape = useDrawingStore(state => state.setDraftShape);
   const addToHistory = useDrawingStore(state => state.addToHistory);
   const undo = useDrawingStore(state => state.undo);
   const redo = useDrawingStore(state => state.redo);
   const canUndo = useDrawingStore(state => state.canUndo);
   const canRedo = useDrawingStore(state => state.canRedo);
   const setCanvasScale = useDrawingStore(state => state.setCanvasScale);
   const setCanvasPosition = useDrawingStore(state => state.setCanvasPosition);
   const setCanvasImageUrl = useDrawingStore(state => state.setCanvasImageUrl);
   const addCommentThread = useDrawingStore(state => state.addCommentThread);
   const addComment = useDrawingStore(state => state.addComment);
   const deleteCommentThread = useDrawingStore(state => state.deleteCommentThread);
   const deleteComment = useDrawingStore(state => state.deleteComment);
   const updateComment = useDrawingStore(state => state.updateComment);
   const setActiveThreadId = useDrawingStore(state => state.setActiveThreadId);
   const setInlineInputThreadId = useDrawingStore(state => state.setInlineInputThreadId);
   const updateThreadPosition = useDrawingStore(state => state.updateThreadPosition);

   // layer states
   const setLayers = useDrawingStore(state => state.setLayers);
   const setCurrentLayerId = useDrawingStore(state => state.setCurrentLayerId);
   const currentLayerId = useDrawingStore(state => state.currentLayerId);
   const isLayerVisible = useDrawingStore(state => state.isLayerVisible);

   // layer panel state
   const [showLayerPanel, setShowLayerPanel] = useState(false);

   // 캔버스 데이터 로드
   useCanvasData(
      canvasId,
      setShapes,
      addToHistory,
      setTool,
      setCanvasImageUrl,
      setLayers,
      setCurrentLayerId,
      myUserId,
      addCommentThread,
   );

   // 로딩 상태 관리
   useEffect(() => {
      if (canvasId) {
         // canvasId가 있으면 API 로딩을 기다림
         if (canvasImageUrl !== null) {
            setIsLoading(false);
            setError(null);
         }
      } else {
         // canvasId가 없으면 테스트 모드로 즉시 로딩 완료
         setIsLoading(false);
         setError(null);
      }
   }, [canvasId, canvasImageUrl]);

   // WebSocket 연결 및 실시간 그리기
   // shapes를 useRef로 참조하여 handleCanvasUpdate 안정화
   const shapesRef = useRef(shapes);
   shapesRef.current = shapes;

   const handleCanvasUpdate = useCallback(
      data => {
         console.log('🎨 KonvaTest handleCanvasUpdate 호출됨:', data);

         // 배열 페이로드(배치 동기화) 지원: 각 항목을 동일 로직으로 처리
         if (Array.isArray(data)) {
            data.forEach(item => handleCanvasUpdate(item));
            return;
         }

         // 말풍선 관련 데이터 처리
         if (data && data.action) {
            switch (data.action) {
               case 'comment_create':
                  // 말풍선 생성 (첫 댓글 포함)
                  console.log('💬 말풍선 생성 데이터 수신:', data);
                  if (data.layer_comment_id && data.content) {
                     const realThreadId = `comment_${data.layer_comment_id}`;

                     // 이미 같은 layer_comment_id를 가진 말풍선이 있는지 확인
                     const existingThread = commentThreads.find(t => t.layer_comment_id === data.layer_comment_id);
                     if (!existingThread) {
                        // 대기 중(미매핑) 말풍선 찾기: 좌표 근접치 기반 (id 패턴 의존 제거)
                        const pendingList = commentThreads.filter(t => t.layer_comment_id == null);
                        let tempThread = null;
                        if (pendingList.length) {
                           const candidates = pendingList
                              .map(t => ({
                                 t,
                                 dx: Math.abs((t.x ?? 0) - (data.x ?? 0)),
                                 dy: Math.abs((t.y ?? 0) - (data.y ?? 0)),
                              }))
                              .filter(o => o.dx + o.dy < 120) // 허용 거리 증가
                              .sort((a, b) => a.dx + a.dy - (b.dx + b.dy));
                           tempThread = candidates[0]?.t || pendingList[0] || null;
                        }

                        if (tempThread) {
                           // 기존 말풍선을 in-place 업데이트(동일 id 유지)
                           const updatedThread = {
                              ...tempThread,
                              layer_comment_id: data.layer_comment_id,
                              comments: [
                                 {
                                    id: `thread_${data.thread_id}`,
                                    content: data.content,
                                    author:
                                       data.nickname || (data.creator_id === myUserId ? me?.name || '나' : '상대방'),
                                    timestamp: data.timestamp || new Date().toISOString(),
                                    thread_id: data.thread_id,
                                    creator_id: data.creator_id,
                                    profile_image: data.profile_image,
                                 },
                              ],
                              creator_id: data.creator_id,
                              profile_image: data.profile_image,
                           };

                           // 삭제 후 동일 id로 재추가하여 갱신 (comments 포함)
                           deleteCommentThread(tempThread.id);
                           addCommentThread(updatedThread);

                           // active 유지
                           if (activeThreadId === tempThread.id) {
                              setActiveThreadId(tempThread.id);
                           }

                           console.log('✅ 대기 말풍선 in-place 업데이트 완료:', {
                              id: tempThread.id,
                              realId: realThreadId,
                           });
                        } else {
                           // 대기 말풍선이 없으면 새로 생성 (다른 사용자가 생성한 경우)
                           addCommentThread({
                              id: realThreadId,
                              x: data.x,
                              y: data.y,
                              comments: [
                                 {
                                    id: `thread_${data.thread_id}`,
                                    content: data.content,
                                    author:
                                       data.nickname || (data.creator_id === myUserId ? me?.name || '나' : '상대방'),
                                    timestamp: data.timestamp || new Date().toISOString(),
                                    thread_id: data.thread_id,
                                    creator_id: data.creator_id,
                                    profile_image: data.profile_image,
                                 },
                              ],
                              layer_comment_id: data.layer_comment_id,
                              creator_id: data.creator_id,
                              profile_image: data.profile_image,
                           });
                           console.log('✅ 새 말풍선 생성 완료:', { threadId: realThreadId });
                        }
                     } else {
                        console.log('⚠️ 이미 존재하는 말풍선:', { layer_comment_id: data.layer_comment_id });
                     }
                  }
                  break;

               case 'comment_add_thread':
                  // 기존 말풍선에 댓글 추가
                  console.log('💬 댓글 추가 데이터 수신:', data);
                  if (data.layer_comment_id && data.thread_id && data.content) {
                     // 해당 말풍선 찾아서 댓글 추가
                     const threads = commentThreads.filter(t => t.layer_comment_id === data.layer_comment_id);
                     console.log('🔍 찾은 말풍선:', threads.length, '개');

                     threads.forEach(thread => {
                        const newComment = {
                           id: `thread_${data.thread_id}`,
                           content: data.content,
                           author: data.nickname || (data.creator_id === myUserId ? me?.name || '나' : '상대방'),
                           timestamp: data.timestamp || new Date().toISOString(),
                           thread_id: data.thread_id,
                           creator_id: data.creator_id,
                           profile_image: data.profile_image,
                        };

                        addComment(thread.id, newComment);
                        console.log('✅ 댓글 추가 완료:', { threadId: thread.id, commentId: newComment.id });
                     });
                  }
                  break;

               case 'comment_delete':
                  // 말풍선 삭제
                  console.log('🗑️ 말풍선 삭제 데이터 수신:', data);
                  if (data.layer_comment_id) {
                     const threads = commentThreads.filter(t => t.layer_comment_id === data.layer_comment_id);
                     threads.forEach(thread => {
                        deleteCommentThread(thread.id);
                     });
                  }
                  break;

               case 'comment_thread_delete':
                  // 말풍선 내 특정 댓글 삭제
                  console.log('🗑️ 댓글 삭제 데이터 수신:', data);
                  if (data.layer_comment_id && data.thread_id) {
                     const threads = commentThreads.filter(t => t.layer_comment_id === data.layer_comment_id);
                     threads.forEach(thread => {
                        const comment = thread.comments.find(c => c.thread_id === data.thread_id);
                        if (comment) {
                           deleteComment(thread.id, comment.id);
                           console.log('✅ 댓글 삭제 완료:', {
                              threadId: thread.id,
                              commentId: comment.id,
                              thread_id: data.thread_id,
                           });
                        }
                     });
                  }
                  break;

               case 'comment_move':
                  // 말풍선 위치 이동 브로드캐스트 처리
                  console.log('📍 말풍선 이동 데이터 수신:', data);
                  if (data.layer_comment_id && typeof data.new_x === 'number' && typeof data.new_y === 'number') {
                     const threads = commentThreads.filter(t => t.layer_comment_id === data.layer_comment_id);
                     threads.forEach(thread => {
                        updateThreadPosition(thread.id, data.new_x, data.new_y);
                        console.log('✅ 말풍선 위치 갱신:', { threadId: thread.id, x: data.new_x, y: data.new_y });
                     });
                  }
                  break;
            }
            return; // 말풍선 데이터는 shapes 처리하지 않음
         }

         // 수신된 개별 객체를 shapes 배열에 추가
         if (data && data.object_type) {
            // 서버 생성 echo → 로컬 최근 도형과 근사 매칭 후 object_id만 주입, 실패 시 append
            const lower = String(data.object_type || '').toLowerCase();
            const isLine = lower === 'pen' || lower === 'line';
            const type = isLine ? 'line' : lower === 'rectangle' ? 'rect' : lower === 'circle' ? 'circle' : lower;
            // points 배열 형식 통일
            let processedPoints = [];
            if (Array.isArray(data.points)) {
               processedPoints = data.points.length > 0 && typeof data.points[0] === 'object'
                  ? data.points.flatMap(p => [Number(p.x || 0), Number(p.y || 0)])
                  : data.points.map(Number);
            }
            const serverShape = {
               type,
               x: Number(data.x) || 0,
               y: Number(data.y) || 0,
               points: processedPoints,
               stroke: data.stroke || '#ff0000',
               strokeWidth: 4,
               radius: Number(data.radius) || 0,
               width: Number(data.width) || 0,
               height: Number(data.height) || 0,
               object_id: data.canvas_layer_object_id || data.object_id,
               layerId: data.canvas_layer_id,
            };

            setShapes(prev => {
               const objectId = serverShape.object_id;
               if (!objectId) return prev; // 서버 확정 ID 없으면 스킵
               // 후보: 같은 타입, 같은 레이어, object_id 없음, 최근 것부터 검사
               const tolerance = 10; // px
               for (let i = prev.length - 1; i >= 0; i--) {
                  const sh = prev[i];
                  if (!sh || sh.object_id || sh.type !== serverShape.type || sh.layerId !== serverShape.layerId) continue;
                  // 근사 매칭: rect/circle은 x,y 근접, line은 첫 포인트/시작점 근접
                  if (serverShape.type === 'line') {
                     const sx = serverShape.points?.[0];
                     const sy = serverShape.points?.[1];
                     const lx = Array.isArray(sh.points) ? sh.points[0] : undefined;
                     const ly = Array.isArray(sh.points) ? sh.points[1] : undefined;
                     const ok = [sx, sy, lx, ly].every(n => typeof n === 'number');
                     if (ok && Math.abs(sx - lx) + Math.abs(sy - ly) <= tolerance * 2) {
                        const updated = [...prev];
                        updated[i] = { ...sh, object_id: objectId };
                        return updated;
                     }
                  } else {
                     const ok =
                        Math.abs((sh.x || 0) - (serverShape.x || 0)) <= tolerance &&
                        Math.abs((sh.y || 0) - (serverShape.y || 0)) <= tolerance;
                     if (ok) {
                        const updated = [...prev];
                        updated[i] = { ...sh, object_id: objectId };
                        return updated;
                     }
                  }
               }
               // 매칭 실패 → append (서버에서 온 확정 객체)
               const newShape = {
                  id: `${serverShape.type}_${objectId}`,
                  ...serverShape,
                  tension: 0,
                  lineCap: 'round',
                  lineJoin: 'round',
                  globalCompositeOperation: 'source-over',
               };
               return [...prev, newShape];
            });
            return;
         }

         // 객체 이동 브로드캐스트 처리
         if (data && data.action === 'object_move' && typeof data.object_id !== 'undefined') {
            const { object_id, new_x, new_y, new_points } = data;
            setShapes(prev => prev.map(sh => (
               sh.object_id === object_id
                  ? {
                       ...sh,
                       x: typeof new_x === 'number' ? new_x : sh.x,
                       y: typeof new_y === 'number' ? new_y : sh.y,
                       points: Array.isArray(new_points)
                          ? (new_points.length > 0 && typeof new_points[0] === 'object'
                               ? new_points.flatMap(p => [Number(p.x || 0), Number(p.y || 0)])
                               : new_points.map(Number))
                          : sh.points,
                    }
                  : sh
            )));
            return;
         }
      },
      [
         addToHistory,
         addComment,
         addCommentThread,
         commentThreads,
         deleteComment,
         deleteCommentThread,
         me?.name,
         myUserId,
         activeThreadId,
         setActiveThreadId,
      ], // 말풍선 관련 의존성 추가
   );

   const {
      sendCanvasUpdate,
      sendCanvasErase,
      sendCanvasCommentCreate,
      sendCanvasCommentAdd,
      sendCanvasCommentDelete,
      sendCanvasCommentThreadDelete,
      sendCanvasCommentMove,
      sendCanvasObjectMove,
   } = useCanvasSocket(canvasId, myUserId, me?.name, handleCanvasUpdate, currentLayerId);

   // 그리기 완료 상태를 추적
   const [isDrawingComplete, setIsDrawingComplete] = useState(false);

   // 그리기가 완료되었을 때만 소켓 전송
   useEffect(() => {
      if (isDrawingComplete && shapes.length > 0) {
         sendCanvasUpdate(shapes);
         setIsDrawingComplete(false); // 초기화
      }
   }, [isDrawingComplete, shapes, sendCanvasUpdate]);

   useEffect(() => {
      if (tool === 'select' && selectedId && transformerRef.current) {
         const stage = stageRef.current;
         if (!stage) return;
         const selectedNode = stage.findOne('#' + selectedId);
         if (selectedNode) {
            transformerRef.current.nodes([selectedNode]);
            transformerRef.current.getLayer().batchDraw();
         }
      }
   }, [selectedId, tool, shapes]);

   const handleWheel = e => {
      e.evt.preventDefault();

      const stage = stageRef.current;
      if (!stage) return;

      const oldScale = canvasScale;
      const pointer = stage.getPointerPosition();

      const mousePointTo = {
         x: (pointer.x - canvasX) / oldScale,
         y: (pointer.y - canvasY) / oldScale,
      };

      const scaleBy = 1.1;
      const newScale = e.evt.deltaY < 0 ? oldScale * scaleBy : oldScale / scaleBy;
      // ★ NEW: 최대 배율을 원본 픽셀×DPR 기반으로 제한
      const clampedScale = Math.max(1, Math.min(MAX_CANVAS_SCALE, newScale));

      let newX = pointer.x - mousePointTo.x * clampedScale;
      let newY = pointer.y - mousePointTo.y * clampedScale;

      // 경계 처리
      if (clampedScale <= 1) {
         newX = 0;
         newY = 0;
      } else {
         const scaledWidth = width * clampedScale;
         const scaledHeight = height * clampedScale;
         const maxX = 0;
         const minX = width - scaledWidth;
         const maxY = 0;
         const minY = height - scaledHeight;

         newX = Math.max(minX, Math.min(maxX, newX));
         newY = Math.max(minY, Math.min(maxY, newY));
      }

      setCanvasScale(clampedScale);
      setCanvasPosition(newX, newY);
   };

   const getPointerPos = () => {
      const stage = stageRef.current;
      if (!stage) return { x: 0, y: 0 };
      const p = stage.getPointerPosition();
      if (!p) return { x: 0, y: 0 };

      // Account for canvas zoom and pan
      const adjustedX = (p.x - canvasX) / canvasScale;
      const adjustedY = (p.y - canvasY) / canvasScale;

      // Then account for the Group's offset and scale
      const rawX = (adjustedX - offsetX) / scale;
      const rawY = (adjustedY - offsetY) / scale;

      return {
         x: Math.max(0, Math.min(CANVAS_W, rawX)),
         y: Math.max(0, Math.min(CANVAS_H, rawY)),
      };
   };

   const handleMouseDown = e => {
      if (!image) return;

      if (tool === 'hand') {
         setIsPanning(true);
         const stage = stageRef.current;
         if (stage) {
            const pos = stage.getPointerPosition();
            setPanStart({
               x: pos.x - canvasX,
               y: pos.y - canvasY,
            });
         }
         return;
      }

      if (tool === 'comment') {
         const pos = getPointerPos();
         if (pos.x >= 0 && pos.x <= CANVAS_W && pos.y >= 0 && pos.y <= CANVAS_H) {
            const threadId = addCommentThread(pos.x, pos.y);
            setInlineInputThreadId(threadId);
            setTool('select');
            console.log('[COMMENT:create]', { pos, threadId });
         }
         return;
      }

      if (tool === 'select') {
         const clickedOnEmpty = e.target === e.target.getStage() || e.target === e.target.getLayer();
         if (clickedOnEmpty) {
            setSelectedId(null);
         }
         return;
      }

      const clickedOnEmpty = e.target === e.target.getStage() || e.target === e.target.getLayer();
      if (clickedOnEmpty) {
         if (activeThreadId) setActiveThreadId(null);
         if (inlineInputThreadId) {
            const thread = commentThreads.find(t => t.id === inlineInputThreadId);
            if (thread && thread.comments.length === 0) {
               deleteCommentThread(inlineInputThreadId);
               console.log('[COMMENT:delete-empty-on-click]', { threadId: inlineInputThreadId });
            }
            setInlineInputThreadId(null);
         }
      }

      if (tool === 'eraser') return;

      const pos = getPointerPos();
      if (pos.x < 0 || pos.x > CANVAS_W || pos.y < 0 || pos.y > CANVAS_H) return;

      if (tool === 'pen') {
         const line = {
            id: `line_${Date.now()}`,
            type: 'line',
            tool,
            points: [pos.x, pos.y],
            stroke: strokeColor,
            strokeWidth,
            tension: 0,
            lineCap: 'round',
            lineJoin: 'round',
            globalCompositeOperation: 'source-over',
            layerId: currentLayerId, // 현재 레이어 ID 할당
         };
         console.log('[DRAW:start]', { tool, start: pos, line });
         setShapes(prev => [...prev, line]);
      } else if (tool === 'rect') {
         setDraftShape({
            id: `rect_${Date.now()}`,
            type: 'rect',
            x: pos.x,
            y: pos.y,
            width: 0,
            height: 0,
            stroke: strokeColor,
            strokeWidth,
            layerId: currentLayerId, // 현재 레이어 ID 할당
         });
         console.log('[DRAW:start]', { tool, start: pos });
      } else if (tool === 'circle') {
         setDraftShape({
            id: `circle_${Date.now()}`,
            type: 'circle',
            startX: pos.x,
            startY: pos.y,
            x: pos.x,
            y: pos.y,
            radius: 0,
            stroke: strokeColor,
            strokeWidth,
            layerId: currentLayerId, // 현재 레이어 ID 할당
         });
         console.log('[DRAW:start]', { tool, start: pos });
      }
      setIsDrawing(true);
   };

   const handleMouseMove = () => {
      if (tool === 'hand' && isPanning) {
         const stage = stageRef.current;
         if (stage) {
            const pos = stage.getPointerPosition();
            let newX = pos.x - panStart.x;
            let newY = pos.y - panStart.y;

            const scaledWidth = width * canvasScale;
            const scaledHeight = height * canvasScale;

            if (canvasScale <= 1) {
               newX = 0;
               newY = 0;
            } else {
               const maxX = 0;
               const minX = width - scaledWidth;
               const maxY = 0;
               const minY = height - scaledHeight;

               newX = Math.max(minX, Math.min(maxX, newX));
               newY = Math.max(minY, Math.min(maxY, newY));
            }

            setCanvasPosition(newX, newY);
         }
         return;
      }

      if (!isDrawing) return;
      const pos = getPointerPos();

      if (pos.x <= 0 || pos.x >= CANVAS_W || pos.y <= 0 || pos.y >= CANVAS_H) {
         handleMouseUp();
         return;
      }
      if (tool === 'pen') {
         setShapes(prev => {
            if (!prev.length) return prev;
            const next = [...prev];
            const last = next[next.length - 1];
            if (last && last.type === 'line') {
               last.points = [...(last.points || []), pos.x, pos.y];
               console.log('[DRAW:update]', { tool, addedPoint: pos, totalPoints: last.points.length });
            }
            return next;
         });
      } else if (tool === 'rect' && draftShape) {
         const w = pos.x - draftShape.x;
         const h = pos.y - draftShape.y;
         setDraftShape({ ...draftShape, width: w, height: h });
         console.log('[DRAW:update]', { tool, draft: { x: draftShape.x, y: draftShape.y, width: w, height: h } });
      } else if (tool === 'circle' && draftShape) {
         const dx = pos.x - draftShape.startX;
         const dy = pos.y - draftShape.startY;
         const r = Math.sqrt(dx * dx + dy * dy) / 2;
         const centerX = (draftShape.startX + pos.x) / 2;
         const centerY = (draftShape.startY + pos.y) / 2;
         setDraftShape({ ...draftShape, x: centerX, y: centerY, radius: r });
         console.log('[DRAW:update]', { tool, draft: { x: centerX, y: centerY, radius: r } });
      }
   };

   const handleMouseUp = () => {
      if (tool === 'hand' && isPanning) {
         setIsPanning(false);
         return;
      }

      if (!isDrawing) return;
      let finalShapes = shapes;
      if (draftShape) {
         finalShapes = [...shapes, draftShape];
         console.log('[DRAW:end]', { tool, finalized: draftShape });
         setDraftShape(null);
      }
      if (!draftShape && tool === 'pen') {
         const last = shapes[shapes.length - 1];
         if (last && last.type === 'line') {
            console.log('[DRAW:end]', { tool, pointsCount: last.points.length, last });
         }
      }
      addToHistory(finalShapes);
      setIsDrawing(false);

      // 그리기 완료 상태 설정 (소켓 전송 트리거)
      setIsDrawingComplete(true);
   };

   if (isLoading) {
      return (
         <div
            style={{
               width: '100%',
               height: '100vh',
               display: 'flex',
               justifyContent: 'center',
               alignItems: 'center',
               flexDirection: 'column',
               background: '#f5f5f5',
            }}>
            <div style={{ fontSize: '18px', color: '#666', marginBottom: '10px' }}>캔버스를 로딩 중입니다...</div>
            <div style={{ fontSize: '14px', color: '#999' }}>Canvas ID: {canvasId || '테스트 모드'}</div>
         </div>
      );
   }

   if (error) {
      return (
         <div
            style={{
               width: '100%',
               height: '100vh',
               display: 'flex',
               justifyContent: 'center',
               alignItems: 'center',
               flexDirection: 'column',
               background: '#f5f5f5',
            }}>
            <div style={{ fontSize: '18px', color: '#e74c3c', marginBottom: '10px' }}>
               캔버스 로딩 중 오류가 발생했습니다
            </div>
            <div style={{ fontSize: '14px', color: '#999' }}>{error}</div>
         </div>
      );
   }

   return (
      <div ref={containerRef} style={{ width: '100%', height: '100vh', position: 'relative', overflow: 'hidden' }}>
         <button
            className="chatroom__back"
            onClick={() => navigate(-1)}
            style={{
               position: 'absolute',
               top: 16,
               left: 16,
               zIndex: 20,
               background: 'transparent',
               border: 0,
               padding: 0,
               color: '#555',
               textDecoration: 'none',
               fontSize: 18,
               cursor: 'pointer',
            }}>
            ←
         </button>
         <Stage
            ref={stageRef}
            width={width}
            height={height}
            scaleX={canvasScale}
            scaleY={canvasScale}
            x={canvasX}
            y={canvasY}
            pixelRatio={window.devicePixelRatio || 2}
            style={{
               background: '#eee',
               cursor:
                  tool === 'hand'
                     ? isPanning
                        ? 'grabbing'
                        : 'grab'
                     : tool === 'pen'
                       ? `url("${penCursorSvg}") 2 22, crosshair`
                       : tool === 'eraser'
                         ? `url("${eraserCursorSvg}") 12 12, crosshair`
                         : tool === 'rect'
                           ? `url("${rectCursorSvg}") 12 12, crosshair`
                           : tool === 'circle'
                             ? `url("${circleCursorSvg}") 12 12, crosshair`
                             : tool === 'comment'
                               ? 'pointer'
                               : 'default',
            }}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
            onWheel={handleWheel}
            onTouchStart={handleMouseDown}
            onTouchMove={handleMouseMove}
            onTouchEnd={handleMouseUp}>
            <Layer>
               <Group
                  x={offsetX}
                  y={offsetY}
                  scaleX={scale}
                  scaleY={scale}
                  clip={{ x: 0, y: 0, width: CANVAS_W, height: CANVAS_H }}>
                  {image && (
                     <KonvaImage
                        listening={false}
                        image={image}
                        // contain 배치
                        x={(() => {
                           const imgScale = imgFitScale; // ★ NEW: 재계산 제거
                           return (CANVAS_W - image.width * imgScale) / 2;
                        })()}
                        y={(() => {
                           const imgScale = imgFitScale; // ★ NEW
                           return (CANVAS_H - image.height * imgScale) / 2;
                        })()}
                        width={(() => {
                           const imgScale = imgFitScale; // ★ NEW
                           return image.width * imgScale;
                        })()}
                        height={(() => {
                           const imgScale = imgFitScale; // ★ NEW
                           return image.height * imgScale;
                        })()}
                        // 이미지 선명도 향상을 위해 false로 설정
                        imageSmoothingEnabled={false}
                     />
                  )}

                  {(Array.isArray(shapes) ? shapes : []).map(s => {
                     const isSelected = s.id === selectedId;
                     // 레이어가 보이지 않으면 렌더링하지 않음

                     if (s.type === 'line') {
                       const pts = Array.isArray(s.points)
                          ? s.points
                              .map(n => (Number.isFinite(n) ? Number(n) : 0))
                          : [];
                       const sw = Number.isFinite(s.strokeWidth) ? Number(s.strokeWidth) : 1;
                       return (
                          <Line
                             key={s.id}
                             id={s.id}
                             points={pts}
                             stroke={s.stroke || '#000'}
                             strokeWidth={sw}
                             tension={Number.isFinite(s.tension) ? Number(s.tension) : 0}
                             lineCap={s.lineCap || 'round'}
                             lineJoin={s.lineJoin || 'round'}
                             globalCompositeOperation={s.globalCompositeOperation || 'source-over'}
                             strokeScaleEnabled={false} // ★ NEW: 확대 시 선두께 고정
                             onClick={() => {
                                if (tool === 'select') setSelectedId(s.id);
                                if (tool === 'eraser') {
                                   // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                   if (s.layerId === currentLayerId) {
                                      const newShapes = shapes.filter(shape => shape.id !== s.id);
                                      addToHistory(newShapes);

                                      // 백엔드에 지우개 삭제 이벤트 전송
                                      sendCanvasErase({ objectIds: [s.id] });

                                      console.log('[ERASER:delete]', { id: s.id, layerId: s.layerId });
                                   } else {
                                      console.log('[ERASER:blocked]', {
                                         id: s.id,
                                         shapeLayerId: s.layerId,
                                         currentLayerId,
                                         reason: 'Layer ID mismatch',
                                      });
                                   }
                                }
                             }}
                             onTap={() => {
                                if (tool === 'select') setSelectedId(s.id);
                                if (tool === 'eraser') {
                                   // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                   if (s.layerId === currentLayerId) {
                                      const newShapes = shapes.filter(shape => shape.id !== s.id);
                                      addToHistory(newShapes);

                                      // 백엔드에 지우개 삭제 이벤트 전송
                                      sendCanvasErase({ objectIds: [s.id] });

                                      console.log('[ERASER:delete]', { id: s.id, layerId: s.layerId });
                                   } else {
                                      console.log('[ERASER:blocked]', {
                                         id: s.id,
                                         shapeLayerId: s.layerId,
                                         currentLayerId,
                                         reason: 'Layer ID mismatch',
                                      });
                                   }
                                }
                             }}
                             draggable={tool === 'select' && isSelected && !!s.object_id}
                             opacity={isSelected ? 0.7 : 1}
                             hitStrokeWidth={20}
                          />
                       );
                    }
                     if (s.type === 'rect') {
                        const norm = normalizeRect(s);
                        const w = Number.isFinite(norm.width) ? Math.abs(Number(norm.width)) : 0;
                        const h = Number.isFinite(norm.height) ? Math.abs(Number(norm.height)) : 0;
                        const sw = Number.isFinite(s.strokeWidth) ? Number(s.strokeWidth) : 1;
                        return (
                           <Rect
                              key={s.id}
                              id={s.id}
                              x={norm.x}
                              y={norm.y}
                              width={Math.abs(norm.width)}
                              height={Math.abs(norm.height)}
                              stroke={s.stroke}
                              strokeWidth={s.strokeWidth}
                              strokeScaleEnabled={false} // ★ NEW
                              onClick={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                    if (s.layerId === currentLayerId) {
                                       const newShapes = shapes.filter(shape => shape.id !== s.id);
                                       addToHistory(newShapes);

                                       // 백엔드에 지우개 삭제 이벤트 전송
                                       sendCanvasErase({ objectIds: [s.id] });

                                       console.log('[ERASER:delete]', { id: s.id, layerId: s.layerId });
                                    } else {
                                       console.log('[ERASER:blocked]', {
                                          id: s.id,
                                          shapeLayerId: s.layerId,
                                          currentLayerId,
                                          reason: 'Layer ID mismatch',
                                       });
                                    }
                                 }
                              }}
                              onTap={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                    if (s.layerId === currentLayerId) {
                                       const newShapes = shapes.filter(shape => shape.id !== s.id);
                                       addToHistory(newShapes);

                                       // 백엔드에 지우개 삭제 이벤트 전송
                                       sendCanvasErase({ objectIds: [s.id] });

                                       console.log('[ERASER:delete]', { id: s.id, layerId: s.layerId });
                                    } else {
                                       console.log('[ERASER:blocked]', {
                                          id: s.id,
                                          shapeLayerId: s.layerId,
                                          currentLayerId,
                                          reason: 'Layer ID mismatch',
                                       });
                                    }
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
                              onDragEnd={e => {
                                 const nx = Math.max(0, Math.min(CANVAS_W, e.target.x()));
                                 const ny = Math.max(0, Math.min(CANVAS_H, e.target.y()));
                                 setShapes(prev => prev.map(sh => (sh.id === s.id ? { ...sh, x: nx, y: ny } : sh)));
                                 if (s.layerId === currentLayerId && s.object_id) {
                                    sendCanvasObjectMove({ object_id: s.object_id, new_x: nx, new_y: ny });
                                 }
                                 console.log('[OBJECT:move]', { id: s.id, object_id: s.object_id, x: nx, y: ny });
                              }}
                           />
                        );
                     }
                     if (s.type === 'circle') {
                        return (
                           <Circle
                              key={s.id}
                              id={s.id}
                              x={s.x}
                              y={s.y}
                              radius={Math.max(0, s.radius)}
                              stroke={s.stroke}
                              strokeWidth={s.strokeWidth}
                              strokeScaleEnabled={false} // ★ NEW
                              onClick={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                    if (s.layerId === currentLayerId) {
                                       const newShapes = shapes.filter(shape => shape.id !== s.id);
                                       addToHistory(newShapes);

                                       // 백엔드에 지우개 삭제 이벤트 전송
                                       sendCanvasErase({ objectIds: [s.id] });

                                       console.log('[ERASER:delete]', { id: s.id, layerId: s.layerId });
                                    } else {
                                       console.log('[ERASER:blocked]', {
                                          id: s.id,
                                          shapeLayerId: s.layerId,
                                          currentLayerId,
                                          reason: 'Layer ID mismatch',
                                       });
                                    }
                                 }
                              }}
                              onTap={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                    if (s.layerId === currentLayerId) {
                                       const newShapes = shapes.filter(shape => shape.id !== s.id);
                                       addToHistory(newShapes);

                                       // 백엔드에 지우개 삭제 이벤트 전송
                                       sendCanvasErase({ objectIds: [s.id] });

                                       console.log('[ERASER:delete]', { id: s.id, layerId: s.layerId });
                                    } else {
                                       console.log('[ERASER:blocked]', {
                                          id: s.id,
                                          shapeLayerId: s.layerId,
                                          currentLayerId,
                                          reason: 'Layer ID mismatch',
                                       });
                                    }
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
                              onDragEnd={e => {
                                 const nx = Math.max(0, Math.min(CANVAS_W, e.target.x()));
                                 const ny = Math.max(0, Math.min(CANVAS_H, e.target.y()));
                                 setShapes(prev => prev.map(sh => (sh.id === s.id ? { ...sh, x: nx, y: ny } : sh)));
                                 console.log('[OBJECT:move]', { id: s.id, object_id: s.object_id, x: nx, y: ny });
                              }}
                           />
                        );
                     }
                     return null;
                  })}

                  {tool === 'select' && selectedId && (
                     <Transformer
                        ref={transformerRef}
                        rotateEnabled={false}
                        boundBoxFunc={(oldBox, newBox) => {
                           if (newBox.width < 5 || newBox.height < 5) {
                              return oldBox;
                           }
                           return newBox;
                        }}
                     />
                  )}

                  {draftShape && draftShape.type === 'rect' && (
                     <Rect
                        x={normalizeRect(draftShape).x}
                        y={normalizeRect(draftShape).y}
                        width={Math.abs(normalizeRect(draftShape).width)}
                        height={Math.abs(normalizeRect(draftShape).height)}
                        stroke={draftShape.stroke}
                        strokeWidth={draftShape.strokeWidth}
                        strokeScaleEnabled={false} // ★ NEW
                     />
                  )}
                  {draftShape && draftShape.type === 'circle' && (
                     <Circle
                        x={draftShape.x}
                        y={draftShape.y}
                        radius={Math.max(0, draftShape.radius)}
                        stroke={draftShape.stroke}
                        strokeWidth={draftShape.strokeWidth}
                        strokeScaleEnabled={false} // ★ NEW
                     />
                  )}

                  {/* Comment Thread Markers */}
                  {commentThreads.map(thread => (
                     <Group
                        key={thread.id}
                        x={thread.x}
                        y={thread.y}
                        draggable
                        onClick={() => {
                           if (thread.comments.length === 0) {
                              setInlineInputThreadId(thread.id);
                              console.log('[COMMENT:inline-input]', { threadId: thread.id });
                           } else {
                              setActiveThreadId(thread.id);
                              console.log('[COMMENT:open]', { threadId: thread.id });
                           }
                        }}
                        onTap={() => {
                           if (thread.comments.length === 0) {
                              setInlineInputThreadId(thread.id);
                              console.log('[COMMENT:inline-input]', { threadId: thread.id });
                           } else {
                              setActiveThreadId(thread.id);
                              console.log('[COMMENT:open]', { threadId: thread.id });
                           }
                        }}
                        onDragEnd={e => {
                           const newX = Math.max(0, Math.min(CANVAS_W, e.target.x()));
                           const newY = Math.max(0, Math.min(CANVAS_H, e.target.y()));
                           updateThreadPosition(thread.id, newX, newY);
                           if (thread.layer_comment_id) {
                              sendCanvasCommentMove({
                                 layer_comment_id: thread.layer_comment_id,
                                 new_x: newX,
                                 new_y: newY,
                              });
                           }
                           console.log('[COMMENT:move]', { threadId: thread.id, x: newX, y: newY });
                        }}>
                        {/* 말풍선 본체 */}
                        <Rect
                           x={-20}
                           y={-25}
                           width={40}
                           height={30}
                           cornerRadius={6}
                           fill="#3b82f6"
                           shadowColor="black"
                           shadowBlur={4}
                           shadowOpacity={0.3}
                           shadowOffsetY={2}
                        />
                        {/* 프로필 이미지 */}
                        {thread.profile_image && (
                           <Group
                              clipFunc={ctx => {
                                 ctx.arc(0, -10, 10, 0, Math.PI * 2, false);
                              }}>
                              <KonvaImage
                                 x={-10}
                                 y={-20}
                                 width={20}
                                 height={20}
                                 src={thread.profile_image}
                                 listening={false}
                              />
                           </Group>
                        )}
                        {/* 말풍선 꼬리 */}
                        <Path data="M -5 5 L 0 12 L 5 5 Z" fill="#3b82f6" />
                        {/* 댓글 개수 표시 */}
                        <Circle
                           x={12}
                           y={-18}
                           radius={8}
                           fill="#ef4444"
                           stroke="white"
                           strokeWidth={2}
                           visible={thread.comments.length > 0}
                        />
                        {/* 댓글 아이콘 (3개 점) */}
                        <Group>
                           <Circle x={-8} y={-10} radius={2} fill="white" />
                           <Circle x={0} y={-10} radius={2} fill="white" />
                           <Circle x={8} y={-10} radius={2} fill="white" />
                        </Group>
                     </Group>
                  ))}
               </Group>
            </Layer>
         </Stage>

         <DrawingToolbar
            tool={tool}
            onToolChange={setTool}
            strokeColor={strokeColor}
            onStrokeColorChange={setStrokeColor}
            onUndo={undo}
            onRedo={redo}
            canUndo={canUndo()}
            canRedo={canRedo()}
            onLayerToggle={() => setShowLayerPanel(!showLayerPanel)}
            showLayerPanel={showLayerPanel}
         />

         {/* Layer Panel */}
         {showLayerPanel && <LayerPanel position={{ x: 20, y: 20 }} onClose={() => setShowLayerPanel(false)} />}

         {/* Inline Comment Input */}
         {inlineInputThreadId &&
            (() => {
               const thread = commentThreads.find(t => t.id === inlineInputThreadId);
               if (!thread) return null;

               const screenX = (thread.x * scale + offsetX) * canvasScale + canvasX;
               const screenY = (thread.y * scale + offsetY) * canvasScale + canvasY;

               return (
                  <InlineCommentInput
                     position={{ x: screenX + 25, y: screenY - 25 }}
                     onSubmit={text => {
                        // 1. 먼저 빈 말풍선을 로컬에 생성 (임시 ID)
                        const tempThreadId = `temp_${Date.now()}`;
                        addCommentThread({
                           id: tempThreadId,
                           x: thread.x,
                           y: thread.y,
                           // 임시 단계에서는 댓글을 미리 넣지 않음 (빈 항목 방지)
                           comments: [],
                           layer_comment_id: null, // 임시로 null 설정
                           creator_id: myUserId,
                           profile_image: me?.profile_image,
                        });

                        // 2. 웹소켓으로 말풍선 생성 전송
                        sendCanvasCommentCreate({
                           x: thread.x,
                           y: thread.y,
                           content: text,
                        }).then(ack => {
                           // 생성 ACK는 레이스를 유발할 수 있으므로, 브로드캐스트(comment_create) 처리에 맡깁니다.
                           // 필요 시 여기서도 비파괴적으로 메타만 기록할 수 있으나, 현재는 로그만 남깁니다.
                           console.log('✅ 말풍선 생성 ACK 수신:', ack);
                        });

                        // 3. 임시 말풍선을 active 상태로 설정
                        setActiveThreadId(tempThreadId);
                        setInlineInputThreadId(null);
                        console.log('[COMMENT:inline-submit]', { tempThreadId, text });
                     }}
                     onCancel={() => {
                        if (thread.comments.length === 0) {
                           deleteCommentThread(thread.id);
                           console.log('[COMMENT:delete-empty]', { threadId: thread.id });
                        }
                        setInlineInputThreadId(null);
                        console.log('[COMMENT:inline-cancel]', { threadId: thread.id });
                     }}
                  />
               );
            })()}

         {/* Comment Panel */}
         {activeThreadId &&
            !inlineInputThreadId &&
            (() => {
               const thread = commentThreads.find(t => t.id === activeThreadId);
               if (!thread) return null;

               const screenX = (thread.x * scale + offsetX) * canvasScale + canvasX;
               const screenY = (thread.y * scale + offsetY) * canvasScale + canvasY;

               const panelWidth = 320;
               const panelHeight = 500;
               const panelX = screenX + 40 > width - panelWidth ? screenX - panelWidth - 20 : screenX + 20;

               let panelY = screenY - 50;
               if (panelY + panelHeight > height - 20) {
                  panelY = height - panelHeight - 20;
               }
               if (panelY < 20) {
                  panelY = 20;
               }

               return (
                  <CommentPanel
                     thread={thread}
                     position={{ x: panelX, y: panelY }}
                     onAddComment={(threadId, content) => {
                        // 웹소켓으로 댓글 추가 전송
                        const thread = commentThreads.find(t => t.id === threadId);
                        console.log('🔍 댓글 추가 시 찾은 thread:', thread);
                        console.log('🔍 현재 commentThreads:', commentThreads);

                        if (thread) {
                           const threadData = {
                              layer_comment_id: thread.layer_comment_id,
                              content: content,
                           };
                           console.log('📤 전송할 threadData:', threadData);
                           sendCanvasCommentAdd(threadData).then(ack => {
                              if (!ack) return;
                              const realTid = ack.thread_id || ack.threadId;
                              // 중복 방지: 동일 thread_id 댓글이 이미 있으면 스킵
                              const latest = commentThreads.find(t => t.id === thread.id);
                              const exists = latest?.comments?.some?.(
                                 c => c.thread_id && realTid && c.thread_id === realTid,
                              );
                              if (exists) return;
                              const newComment = {
                                 id: `thread_${realTid || Date.now()}`,
                                 content: content,
                                 author: ack.creator_id === myUserId ? me?.name || '나' : '상대방',
                                 timestamp: ack.timestamp || new Date().toISOString(),
                                 thread_id: realTid || null,
                                 creator_id: ack.creator_id || myUserId,
                                 profile_image: ack.profile_image || me?.profile_image,
                              };
                              addComment(thread.id, newComment);
                              console.log('✅ ACK로 댓글 즉시 반영:', {
                                 threadId: thread.id,
                                 commentId: newComment.id,
                              });
                           });
                        } else {
                           console.error('❌ thread를 찾을 수 없음:', threadId);
                        }
                        // 로컬 상태 업데이트 제거 - 웹소켓 응답으로만 처리
                        console.log('[COMMENT:add]', { threadId, content });
                     }}
                     onClose={() => setActiveThreadId(null)}
                     onDelete={threadId => {
                        // 웹소켓으로 말풍선 삭제 전송
                        const thread = commentThreads.find(t => t.id === threadId);
                        if (thread) {
                           sendCanvasCommentDelete({
                              layer_comment_id: thread.layer_comment_id,
                           });
                        }
                        deleteCommentThread(threadId);
                        console.log('[COMMENT:delete]', { threadId });
                     }}
                     onDeleteComment={(threadId, commentId) => {
                        // 웹소켓으로 댓글 삭제 전송
                        const thread = commentThreads.find(t => t.id === threadId);
                        if (thread) {
                           const comment = thread.comments.find(c => c.id === commentId);
                           if (comment) {
                              sendCanvasCommentThreadDelete({
                                 layer_comment_id: thread.layer_comment_id,
                                 thread_id: comment.thread_id,
                              });
                           }
                        }
                        deleteComment(threadId, commentId);
                        console.log('[COMMENT:delete-comment]', { threadId, commentId });
                     }}
                     onUpdateComment={(threadId, commentId, newText) => {
                        updateComment(threadId, commentId, newText);
                        console.log('[COMMENT:update-comment]', { threadId, commentId, newText });
                     }}
                  />
               );
            })()}
      </div>
   );
}
