import React, { useEffect, useRef, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Stage, Layer, Group, Image as KonvaImage, Line, Rect, Circle, Transformer, Path } from 'react-konva';
import DrawingToolbar from './DrawingToolbar.jsx';
import CommentPanel from './CommentPanel.jsx';
import InlineCommentInput from './InlineCommentInput.jsx';
import LayerPanel from './LayerPanel.jsx';
import styles from './KonvaTest.module.css';
import useDrawingStore from '../../store/drawingStore.js';
import { useUserStore } from '../../store/userStore';
import { useContainerSize } from '../../hooks/useContainerSize';
import { useHTMLImage } from '../../hooks/useHTMLImage';
import { useCanvasData } from '../../hooks/useCanvasData';
import { compositeCanvasImage, getCanvasRoom, addBookmark, removeBookmark } from '../../apis/canvasApi';
import { getUserBookmarks } from '../../apis/storageApi';
import useCanvasMenu from '../../hooks/useCanvasMenu';
import useCanvasViewport, { CANVAS_W, CANVAS_H } from '../../hooks/useCanvasViewport';
import useDrawingHandlers from '../../hooks/useDrawingHandlers';
import useCanvasSync from '../../hooks/useCanvasSync';
import { normalizeRect } from '../../utils/canvasUtils';
import ActionMenu from './components/ActionMenu.jsx';
import { useToast } from '../../hooks/useToast';
import commentBubbleCursorSvg from '../../assets/comment_bubble_cursor.svg?raw';

export default function KonvaTest() {
   const { canvasId } = useParams();
   const navigate = useNavigate();
   const { me } = useUserStore();
   const { showToast } = useToast();
   const myUserId = me?.user_id || 1;
   const { containerRef, width, height } = useContainerSize();
   const canvasImageUrl = useDrawingStore(state => state.canvasImageUrl);
   const [isLoading, setIsLoading] = useState(true);
   const [error, setError] = useState(null);
   const [mediaId, setMediaId] = useState(null);
   const [isBookmarked, setIsBookmarked] = useState(false);
   const [bookmarkId, setBookmarkId] = useState(null);
   const [isBookmarkLoading, setIsBookmarkLoading] = useState(false);
   const [commentCursorData, setCommentCursorData] = useState(null);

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
   const [isSavingImage, setIsSavingImage] = useState(false);
   const [threadDrag, setThreadDrag] = useState(null);
   const threadWasDraggedRef = useRef(false);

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
   const clearCommentThreads = useDrawingStore(state => state.clearCommentThreads);
   const resetCanvasState = useDrawingStore(state => state.resetCanvasState);
   const setActiveThreadId = useDrawingStore(state => state.setActiveThreadId);
   const setInlineInputThreadId = useDrawingStore(state => state.setInlineInputThreadId);
   const updateThreadPosition = useDrawingStore(state => state.updateThreadPosition);

   // layer states
   const setLayers = useDrawingStore(state => state.setLayers);
   const setCurrentLayerId = useDrawingStore(state => state.setCurrentLayerId);
   const currentLayerId = useDrawingStore(state => state.currentLayerId);
   const layers = useDrawingStore(state => state.layers);
   const layerVisibility = useDrawingStore(state => state.layerVisibility);
   const isLayerVisible = useDrawingStore(state => state.isLayerVisible);
   const toggleLayerVisibility = useDrawingStore(state => state.toggleLayerVisibility);

   // layer panel state
   const [showLayerPanel, setShowLayerPanel] = useState(false);

   const { scale, offsetX, offsetY, handleWheel, getPointerPos, imgFitScale } = useCanvasViewport({
      width,
      height,
      image,
      canvasScale,
      canvasX,
      canvasY,
      setCanvasScale,
      setCanvasPosition,
      stageRef,
   });

   const { isMobile, showMobileMenu, showLayerDropdown, setShowLayerDropdown, setShowMobileMenu } = useCanvasMenu();

   const {
      sendCanvasUpdate,
      sendCanvasErase,
      sendCanvasCommentCreate,
      sendCanvasCommentAdd,
      sendCanvasCommentDelete,
      sendCanvasCommentThreadDelete,
      sendCanvasCommentMove,
      sendCanvasObjectMove,
   } = useCanvasSync({
      setIsDrawing,
      isDrawing,
      draftShape,
      setSelectedId,
      strokeColor,
      strokeWidth,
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
   });

   const { handleMouseDown, handleMouseMove, handleMouseUp, isPanning } = useDrawingHandlers({
      stageRef,
      image,
      tool,
      setTool,
      canvasX,
      canvasY,
      width,
      height,
      canvasScale,
      getPointerPos,
      setCanvasPosition,
      addCommentThread,
      commentThreads,
      inlineInputThreadId,
      deleteCommentThread,
      setInlineInputThreadId,
      activeThreadId,
      setActiveThreadId,
      setDraftShape,
      setIsDrawing,
      isDrawing,
      draftShape,
      setSelectedId,
      strokeColor,
      strokeWidth,
      currentLayerId,
      sendCanvasUpdate,
      CANVAS_W,
      CANVAS_H,
   });

   useEffect(() => {
      let svgSource = commentBubbleCursorSvg;
      if (typeof DOMParser !== 'undefined' && typeof XMLSerializer !== 'undefined') {
         const parser = new DOMParser();
         const doc = parser.parseFromString(commentBubbleCursorSvg, 'image/svg+xml');
         const path = doc.querySelector('path');
         if (path) {
            // 내부는 SVG 에셋에서 이미 흰색으로 채워져 있으므로, 여기서는 테두리만 추가
            path.setAttribute('stroke', '#111827');
            path.setAttribute('stroke-width', '2');
            path.setAttribute('stroke-linejoin', 'round');
         }
         const serializer = new XMLSerializer();
         svgSource = serializer.serializeToString(doc);
      }

      const svgUrl = `data:image/svg+xml;utf8,${encodeURIComponent(svgSource)}`;
      // SVG 에셋의 width/height(34px)에 맞춰 커서 크기 설정
      setCommentCursorData({ url: svgUrl, width: 34, height: 34 });
   }, []);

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
      clearCommentThreads,
   );

   // 로딩 및 북마크 상태 초기화
   useEffect(() => {
      const loadBookmarkState = async () => {
         const idNum = Number(canvasId);
         if (!Number.isFinite(idNum) || idNum <= 0) return;

         try {
            const [canvasInfoResponse, bookmarkResponse] = await Promise.all([
               getCanvasRoom(idNum),
               getUserBookmarks(myUserId),
            ]);

            const canvasInfo = canvasInfoResponse?.data || canvasInfoResponse;
            const canvasMediaId = canvasInfo?.media_id ?? canvasInfo?.media?.media_id ?? null;
            setMediaId(canvasMediaId);

            const bookmarks = bookmarkResponse?.bookmarks || [];
            const matchedBookmark = bookmarks.find(item => {
               const bookmarkMediaId = item?.media?.media_id ?? item?.media_id;
               const bookmarkIdValue = item?.bookmark_id ?? item?.id;
               if (!Number.isFinite(Number(bookmarkMediaId))) return false;
               return Number(bookmarkMediaId) === Number(canvasMediaId) && Number.isFinite(Number(bookmarkIdValue));
            });

            if (matchedBookmark) {
               setIsBookmarked(true);
               setBookmarkId(Number(matchedBookmark.bookmark_id ?? matchedBookmark.id));
            } else {
               setIsBookmarked(false);
               setBookmarkId(null);
            }

            setIsLoading(false);
            setError(null);
         } catch (err) {
            console.error('[bookmark load error]', err);
            setError(err?.response?.data?.message || err?.message || '캔버스 정보를 불러오지 못했습니다.');
            setIsLoading(false);
         }
      };

      if (!canvasId) {
         setIsLoading(false);
         setError(null);
         return;
      }

      if (canvasImageUrl !== null) {
         loadBookmarkState();
      }
   }, [canvasId, canvasImageUrl, myUserId]);

   const handleToggleBookmark = useCallback(async () => {
      if (!mediaId || !Number.isFinite(Number(mediaId))) {
         showToast('북마크할 미디어를 찾을 수 없습니다.');
         return;
      }

      const uid = Number(myUserId);
      if (!Number.isFinite(uid)) {
         showToast('로그인 정보가 필요합니다.');
         return;
      }

      setIsBookmarkLoading(true);
      try {
         if (isBookmarked && Number.isFinite(Number(bookmarkId))) {
            await removeBookmark(Number(bookmarkId));
            setIsBookmarked(false);
            setBookmarkId(null);
            showToast('북마크를 해제했습니다.');
         } else {
            const response = await addBookmark(uid, Number(mediaId));
            const newBookmarkId = response?.bookmark_id ?? response?.data?.bookmark_id;
            setIsBookmarked(true);
            if (Number.isFinite(Number(newBookmarkId))) {
               setBookmarkId(Number(newBookmarkId));
            }
            showToast('북마크에 추가했습니다.');
         }
      } catch (err) {
         console.error('[toggle bookmark error]', err);
         const message =
            err?.response?.data?.detail ||
            err?.response?.data?.message ||
            err?.message ||
            '북마크 처리에 실패했습니다.';
         showToast(message);
      } finally {
         setIsBookmarkLoading(false);
      }
   }, [isBookmarked, bookmarkId, mediaId, myUserId, showToast]);

   // 페이지 이탈 시 말풍선 등 상태 초기화
   useEffect(() => {
      return () => {
         resetCanvasState();
      };
   }, [resetCanvasState]);

   const handleSaveImage = useCallback(async () => {
      const idNum = Number(canvasId);
      if (!Number.isFinite(idNum) || idNum <= 0) {
         showToast('캔버스 ID가 유효하지 않습니다. 저장할 수 없습니다.');
         return;
      }

      if (isSavingImage) return;

      const visibleLayers = Array.isArray(layers)
         ? layers
              .map(layer => layer?.canvas_layer_id)
              .filter(layerId => Number.isFinite(layerId) && layerVisibility?.[layerId] !== false)
         : [];

      if (visibleLayers.length === 0) {
         showToast('저장할 레이어가 없습니다. 레이어를 선택해주세요.');
         return;
      }

      const payload = {
         layer_ids: visibleLayers,
         frontend_canvas_width: CANVAS_W,
         frontend_canvas_height: CANVAS_H,
      };

      setIsSavingImage(true);
      try {
         const result = await compositeCanvasImage(idNum, payload);
         const dataUrl = result?.image_base64;
         if (!dataUrl || typeof dataUrl !== 'string' || !dataUrl.startsWith('data:image')) {
            throw new Error('이미지 데이터가 올바르지 않습니다.');
         }

         const link = document.createElement('a');
         const filename = `canvas-${idNum}-${Date.now()}.png`;
         link.href = dataUrl;
         link.download = filename;
         document.body.appendChild(link);
         link.click();
         document.body.removeChild(link);

         showToast('이미지를 저장했습니다.');
      } catch (error) {
         console.error('[canvas composite error]', error);
         const message = error?.response?.data?.message || error?.message || '이미지 저장에 실패했습니다.';
         showToast(message);
      } finally {
         setIsSavingImage(false);
      }
   }, [canvasId, isSavingImage, layers, layerVisibility, showToast]);

   // 초기 댓글 패널 닫기 (마운트 시에만 한 번 실행)
   const hasInitialized = useRef(false);
   useEffect(() => {
      if (!hasInitialized.current && activeThreadId) {
         setActiveThreadId(null);
         hasInitialized.current = true;
      }
   }, [activeThreadId, setActiveThreadId]);

   useEffect(() => {
      const transformer = transformerRef.current;
      if (!transformer) return;
      const stage = stageRef.current;
      if (!stage) {
         transformer.nodes([]);
         return;
      }
      // 선택 모드가 아니면 Transformer 비활성화
      if (tool !== 'select') {
         transformer.nodes([]);
         return;
      }
      // 선택된 노드가 없으면 Transformer 비활성화
      if (!selectedId) {
         transformer.nodes([]);
         return;
      }
      const selectedNode = stage.findOne('#' + selectedId);
      if (selectedNode) {
         transformer.nodes([selectedNode]);
         transformer.getLayer().batchDraw();
      } else {
         transformer.nodes([]);
      }
   }, [selectedId, tool, shapes]);

   const getThreadScreenPosition = useCallback(
      thread => {
         if (!thread) return { x: 0, y: 0 };
         const screenX = (thread.x * scale + offsetX) * canvasScale + canvasX;
         const screenY = (thread.y * scale + offsetY) * canvasScale + canvasY;
         return { x: screenX, y: screenY };
      },
      [scale, offsetX, offsetY, canvasScale, canvasX, canvasY],
   );

   const handleThreadMarkerMouseDown = (e, thread) => {
      e.stopPropagation();
      e.preventDefault();
      threadWasDraggedRef.current = false;
      if (!containerRef.current || !thread) return;
      const rect = containerRef.current.getBoundingClientRect();
      const pointerX = e.clientX - rect.left;
      const pointerY = e.clientY - rect.top;
      const { x: screenX, y: screenY } = getThreadScreenPosition(thread);
      setThreadDrag({
         id: thread.id,
         layerCommentId: thread.layer_comment_id,
         offsetX: pointerX - screenX,
         offsetY: pointerY - screenY,
         lastX: thread.x,
         lastY: thread.y,
         startPointerX: pointerX,
         startPointerY: pointerY,
      });
   };

   const handleThreadMarkerTouchStart = (e, thread) => {
      e.stopPropagation();
      e.preventDefault();
      threadWasDraggedRef.current = false;
      if (!containerRef.current || !thread) return;
      const touch = e.touches && e.touches[0];
      if (!touch) return;
      const rect = containerRef.current.getBoundingClientRect();
      const pointerX = touch.clientX - rect.left;
      const pointerY = touch.clientY - rect.top;
      const { x: screenX, y: screenY } = getThreadScreenPosition(thread);
      setThreadDrag({
         id: thread.id,
         layerCommentId: thread.layer_comment_id,
         offsetX: pointerX - screenX,
         offsetY: pointerY - screenY,
         lastX: thread.x,
         lastY: thread.y,
         startPointerX: pointerX,
         startPointerY: pointerY,
      });
   };

   const handleContainerPointerMove = e => {
      if (!threadDrag || !containerRef.current) return;
      const isTouchEvent = e.type === 'touchmove';
      const point = isTouchEvent ? e.touches && e.touches[0] : e;
      if (!point) return;

      const rect = containerRef.current.getBoundingClientRect();
      const pointerX = point.clientX - rect.left;
      const pointerY = point.clientY - rect.top;

      if (threadDrag.startPointerX !== undefined && threadDrag.startPointerY !== undefined) {
         const dx = pointerX - threadDrag.startPointerX;
         const dy = pointerY - threadDrag.startPointerY;
         if (!threadWasDraggedRef.current && dx * dx + dy * dy > 4) {
            threadWasDraggedRef.current = true;
         }
      }

      const markerCenterX = pointerX - threadDrag.offsetX;
      const markerCenterY = pointerY - threadDrag.offsetY;

      let rawX = ((markerCenterX - canvasX) / canvasScale - offsetX) / scale;
      let rawY = ((markerCenterY - canvasY) / canvasScale - offsetY) / scale;

      const newX = Math.max(0, Math.min(CANVAS_W, rawX));
      const newY = Math.max(0, Math.min(CANVAS_H, rawY));

      setThreadDrag(prev => (prev ? { ...prev, lastX: newX, lastY: newY } : prev));
      updateThreadPosition(threadDrag.id, newX, newY);
   };

   const handleContainerPointerUp = () => {
      if (!threadDrag) return;
      if (threadDrag.layerCommentId && Number.isFinite(threadDrag.lastX) && Number.isFinite(threadDrag.lastY)) {
         sendCanvasCommentMove({
            layer_comment_id: threadDrag.layerCommentId,
            new_x: threadDrag.lastX,
            new_y: threadDrag.lastY,
         });
      }
      setThreadDrag(null);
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
      <div
         ref={containerRef}
         style={{ width: '100%', height: '100vh', position: 'relative', overflow: 'hidden' }}
         onMouseMove={handleContainerPointerMove}
         onMouseUp={handleContainerPointerUp}
         onMouseLeave={handleContainerPointerUp}
         onTouchMove={handleContainerPointerMove}
         onTouchEnd={handleContainerPointerUp}>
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
         <div
            className={`${styles.actionArea} ${showLayerDropdown ? styles.layerViewMode : ''} ${isMobile && !showMobileMenu && !showLayerDropdown ? styles.mobileCollapsed : ''}`}>
            <div className={styles.hoverZone} />
            <div
               className={`${styles.actionButtons} ${showLayerDropdown ? styles.layerExpanded : ''} ${isMobile && !showMobileMenu ? styles.mobileHidden : ''}`}>
               {/* 웹에서는 기존 버튼들 표시, 모바일에서는 메뉴 상태에 따라 표시 */}
               {(!isMobile || showMobileMenu) &&
                  (showLayerDropdown ? (
                     <div style={{ width: '100%', padding: isMobile ? '8px' : '12px' }}>
                        <div
                           style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              marginBottom: isMobile ? '8px' : '12px',
                              paddingBottom: isMobile ? '6px' : '8px',
                              borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                           }}>
                           <div
                              style={{
                                 fontSize: isMobile ? '13px' : '14px',
                                 fontWeight: 600,
                                 color: '#f9fafb',
                                 display: 'flex',
                                 alignItems: 'center',
                                 gap: isMobile ? '6px' : '8px',
                              }}>
                              <svg
                                 width={isMobile ? '16' : '18'}
                                 height={isMobile ? '16' : '18'}
                                 viewBox="0 0 24 24"
                                 fill="none"
                                 stroke="currentColor"
                                 strokeWidth="2">
                                 <rect x="3" y="3" width="18" height="18" rx="2" />
                                 <rect x="7" y="7" width="10" height="10" rx="1" />
                              </svg>
                              레이어 표시
                           </div>
                           <button
                              onClick={() => setShowLayerDropdown(false)}
                              style={{
                                 width: isMobile ? '20px' : '24px',
                                 height: isMobile ? '20px' : '24px',
                                 border: 'none',
                                 background: 'none',
                                 cursor: 'pointer',
                                 color: '#9ca3af',
                                 display: 'flex',
                                 alignItems: 'center',
                                 justifyContent: 'center',
                                 borderRadius: '4px',
                                 transition: 'all 0.2s',
                              }}
                              onMouseEnter={e => {
                                 e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.1)';
                                 e.currentTarget.style.color = '#f9fafb';
                              }}
                              onMouseLeave={e => {
                                 e.currentTarget.style.backgroundColor = 'transparent';
                                 e.currentTarget.style.color = '#9ca3af';
                              }}>
                              <svg
                                 width="14"
                                 height="14"
                                 viewBox="0 0 24 24"
                                 fill="none"
                                 stroke="currentColor"
                                 strokeWidth="2">
                                 <line x1="18" y1="6" x2="6" y2="18" />
                                 <line x1="6" y1="6" x2="18" y2="18" />
                              </svg>
                           </button>
                        </div>
                        <div style={{ maxHeight: isMobile ? '200px' : '300px', overflowY: 'auto' }}>
                           {layers.length === 0 ? (
                              <div
                                 style={{
                                    padding: isMobile ? '16px' : '20px',
                                    textAlign: 'center',
                                    color: '#9ca3af',
                                    fontSize: isMobile ? '12px' : '13px',
                                 }}>
                                 레이어가 없습니다
                              </div>
                           ) : (
                              layers
                                 .sort((a, b) => b.canvas_layer_id - a.canvas_layer_id)
                                 .map(layer => {
                                    const isVisible = layerVisibility[layer.canvas_layer_id] !== false;
                                    const isCurrentLayer = layer.canvas_layer_id === currentLayerId;

                                    return (
                                       <div
                                          key={layer.canvas_layer_id}
                                          style={{
                                             padding: isMobile ? '8px 10px' : '10px 12px',
                                             display: 'flex',
                                             alignItems: 'center',
                                             gap: isMobile ? '6px' : '8px',
                                             cursor: 'pointer',
                                             transition: 'background 0.2s',
                                             backgroundColor: isCurrentLayer
                                                ? 'rgba(59, 130, 246, 0.2)'
                                                : 'transparent',
                                             borderRadius: '6px',
                                             marginBottom: '4px',
                                          }}
                                          onClick={() => toggleLayerVisibility(layer.canvas_layer_id)}
                                          onMouseEnter={e => {
                                             if (!isCurrentLayer) {
                                                e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.05)';
                                             }
                                          }}
                                          onMouseLeave={e => {
                                             if (!isCurrentLayer) {
                                                e.currentTarget.style.backgroundColor = 'transparent';
                                             }
                                          }}>
                                          <button
                                             onClick={e => {
                                                e.stopPropagation();
                                                toggleLayerVisibility(layer.canvas_layer_id);
                                             }}
                                             style={{
                                                width: '20px',
                                                height: '20px',
                                                border: 'none',
                                                background: 'none',
                                                cursor: 'pointer',
                                                color: isVisible ? '#f9fafb' : '#6b7280',
                                                display: 'flex',
                                                alignItems: 'center',
                                                justifyContent: 'center',
                                             }}>
                                             {isVisible ? (
                                                <svg
                                                   width="16"
                                                   height="16"
                                                   viewBox="0 0 24 24"
                                                   fill="none"
                                                   stroke="currentColor"
                                                   strokeWidth="2">
                                                   <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                                                   <circle cx="12" cy="12" r="3" />
                                                </svg>
                                             ) : (
                                                <svg
                                                   width="16"
                                                   height="16"
                                                   viewBox="0 0 24 24"
                                                   fill="none"
                                                   stroke="currentColor"
                                                   strokeWidth="2">
                                                   <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
                                                   <line x1="1" y1="1" x2="23" y2="23" />
                                                </svg>
                                             )}
                                          </button>
                                          <div style={{ flex: 1, minWidth: 0 }}>
                                             <div
                                                style={{
                                                   fontSize: isMobile ? '12px' : '13px',
                                                   fontWeight: isCurrentLayer ? 600 : 500,
                                                   color: isCurrentLayer ? '#60a5fa' : '#f9fafb',
                                                   whiteSpace: 'nowrap',
                                                   overflow: 'hidden',
                                                   textOverflow: 'ellipsis',
                                                }}>
                                                {layer.layer_name || `사용자 ${layer.user_id}`}
                                             </div>
                                             {isCurrentLayer && (
                                                <div
                                                   style={{
                                                      fontSize: isMobile ? '10px' : '11px',
                                                      color: '#60a5fa',
                                                      marginTop: '2px',
                                                   }}>
                                                   현재 레이어
                                                </div>
                                             )}
                                          </div>
                                       </div>
                                    );
                                 })
                           )}
                        </div>
                     </div>
                  ) : (
                     <ActionMenu
                        styles={styles}
                        isMobile={isMobile}
                        showMobileMenu={showMobileMenu}
                        showLayerDropdown={showLayerDropdown}
                        onOpenLayerDropdown={() => setShowLayerDropdown(true)}
                        onCloseLayerDropdown={() => setShowLayerDropdown(false)}
                        onCloseMobileMenu={() => setShowMobileMenu(false)}
                        layers={layers}
                        layerVisibility={layerVisibility}
                        currentLayerId={currentLayerId}
                        toggleLayerVisibility={toggleLayerVisibility}
                        onSaveImage={handleSaveImage}
                        isSavingImage={isSavingImage}
                        onToggleBookmark={handleToggleBookmark}
                        isBookmarked={isBookmarked}
                        isBookmarkLoading={isBookmarkLoading}
                     />
                  ))}
            </div>
         </div>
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
                               ? commentCursorData
                                  ? `url("${commentCursorData.url}") ${Math.round(commentCursorData.width * 0.5)} ${commentCursorData.height}, pointer`
                                  : 'pointer'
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
                  {draftShape && draftShape.type === 'line' && (
                     <Line
                        points={(Array.isArray(draftShape.points) ? draftShape.points : []).map(n =>
                           Number.isFinite(n) ? Number(n) : 0,
                        )}
                        stroke={draftShape.stroke || '#000'}
                        strokeWidth={Number.isFinite(draftShape.strokeWidth) ? Number(draftShape.strokeWidth) : 1}
                        tension={Number.isFinite(draftShape.tension) ? Number(draftShape.tension) : 0}
                        lineCap={draftShape.lineCap || 'round'}
                        lineJoin={draftShape.lineJoin || 'round'}
                        globalCompositeOperation={draftShape.globalCompositeOperation || 'source-over'}
                        strokeScaleEnabled={false}
                        listening={false}
                     />
                  )}

                  {(Array.isArray(shapes) ? shapes : []).map(s => {
                     const isSelected = s.id === selectedId;
                     // 레이어가 보이지 않으면 렌더링하지 않음
                     if (s.layerId && !isLayerVisible(s.layerId)) return null;

                     if (s.type === 'line') {
                        const pts = Array.isArray(s.points)
                           ? s.points.map(n => (Number.isFinite(n) ? Number(n) : 0))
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
                                    }
                                 }
                              }}
                              draggable={false}
                              opacity={isSelected ? 0.7 : 1}
                              hitStrokeWidth={20}
                           />
                        );
                     }
                     if (s.type === 'rect') {
                        const norm = normalizeRect(s);
                        const nx = Number.isFinite(norm.x) ? Number(norm.x) : 0;
                        const ny = Number.isFinite(norm.y) ? Number(norm.y) : 0;
                        const nw = Number.isFinite(norm.width) ? Math.abs(Number(norm.width)) : 0;
                        const nh = Number.isFinite(norm.height) ? Math.abs(Number(norm.height)) : 0;
                        const swv = Number.isFinite(s.strokeWidth) ? Number(s.strokeWidth) : 1;
                        return (
                           <Rect
                              key={s.id}
                              id={s.id}
                              x={nx}
                              y={ny}
                              width={nw}
                              height={nh}
                              stroke={s.stroke || '#000'}
                              strokeWidth={swv}
                              strokeScaleEnabled={false} // ★ NEW
                              onClick={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    // 내 레이어 ID와 일치하는 객체만 지울 수 있음
                                    if (s.layerId === currentLayerId) {
                                       // 서버-주도: 로컬 상태 수정 없이 삭제 전송만
                                       sendCanvasErase({ objectIds: [s.id] });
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
                                    }
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
                              onDragEnd={e => {
                                 const nx = Math.max(0, Math.min(CANVAS_W, e.target.x()));
                                 const ny = Math.max(0, Math.min(CANVAS_H, e.target.y()));
                                 // 서버-주도: 로컬 좌표 갱신 없이 이동 전송만
                                 if (s.layerId === currentLayerId && s.object_id) {
                                    sendCanvasObjectMove({ object_id: s.object_id, new_x: nx, new_y: ny });
                                 }
                              }}
                           />
                        );
                     }
                     if (s.type === 'circle') {
                        return (
                           <Circle
                              key={s.id}
                              id={s.id}
                              x={Number.isFinite(s.x) ? Number(s.x) : 0}
                              y={Number.isFinite(s.y) ? Number(s.y) : 0}
                              radius={Number.isFinite(s.radius) ? Math.max(0, Number(s.radius)) : 0}
                              stroke={s.stroke || '#000'}
                              strokeWidth={Number.isFinite(s.strokeWidth) ? Number(s.strokeWidth) : 1}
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
                                    }
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
                              onDragEnd={e => {
                                 const nx = Math.max(0, Math.min(CANVAS_W, e.target.x()));
                                 const ny = Math.max(0, Math.min(CANVAS_H, e.target.y()));
                                 // 서버-주도: 로컬 좌표 갱신 없이 이동 전송만 (원은 object_id 없어도 서버가 반영함)
                                 if (s.layerId === currentLayerId && s.object_id) {
                                    sendCanvasObjectMove({ object_id: s.object_id, new_x: nx, new_y: ny });
                                 }
                              }}
                           />
                        );
                     }
                     return null;
                  })}

                  {tool === 'select' && selectedId && (
                     <Transformer
                        ref={transformerRef}
                        resizeEnabled={false}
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
               </Group>
            </Layer>
         </Stage>

         {/* Comment Thread DOM Markers (핀 모양 프로필 아바타 DOM 오버레이) */}
         {commentThreads.map(thread => {
            const firstComment =
               Array.isArray(thread.comments) && thread.comments.length > 0 ? thread.comments[0] : null;
            const avatarSrc = thread.profile_image || firstComment?.profile_image || null;
            const { x: screenX, y: screenY } = getThreadScreenPosition(thread);
            const size = 40;
            const clipId = `thread-pin-${thread.id}`;

            return (
               <div
                  key={thread.id}
                  style={{
                     position: 'absolute',
                     left: screenX - size / 2,
                     top: screenY - size / 2,
                     width: size,
                     height: size,
                     backgroundColor: 'transparent',
                     border: 'none',
                     boxShadow: 'none',
                     display: 'flex',
                     alignItems: 'center',
                     justifyContent: 'center',
                     cursor: 'pointer',
                     zIndex: 15,
                  }}
                  onMouseDown={e => handleThreadMarkerMouseDown(e, thread)}
                  onTouchStart={e => handleThreadMarkerTouchStart(e, thread)}
                  onClick={() => {
                     if (threadWasDraggedRef.current) return;
                     if (thread.comments.length === 0) {
                        setInlineInputThreadId(thread.id);
                     } else {
                        setActiveThreadId(thread.id);
                     }
                  }}>
                  {avatarSrc ? (
                     <svg
                        width={size}
                        height={size}
                        viewBox="0 0 32 32"
                        style={{ display: 'block', pointerEvents: 'none' }}>
                        <defs>
                           <clipPath id={clipId} clipPathUnits="userSpaceOnUse">
                              {/* 핀(마커) 형태 경로 - 이미지 클리핑에 사용 */}
                              <path d="M16 1 C10 1 5 5.8 5 11.7 C5 18.3 12.4 24.9 15.3 27.2 C15.7 27.6 16.3 27.6 16.7 27.2 C19.6 24.9 27 18.3 27 11.7 C27 5.8 22 1 16 1 Z" />
                           </clipPath>
                        </defs>
                        <image
                           href={avatarSrc}
                           width="32"
                           height="32"
                           preserveAspectRatio="xMidYMid slice"
                           clipPath={`url(#${clipId})`}
                        />
                        {/* 핀 외곽선 */}
                        <path
                           d="M16 1 C10 1 5 5.8 5 11.7 C5 18.3 12.4 24.9 15.3 27.2 C15.7 27.6 16.3 27.6 16.7 27.2 C19.6 24.9 27 18.3 27 11.7 C27 5.8 22 1 16 1 Z"
                           fill="none"
                           stroke="#111827"
                           strokeWidth="1"
                        />
                     </svg>
                  ) : (
                     <svg
                        width={size}
                        height={size}
                        viewBox="0 0 32 32"
                        style={{ display: 'block', pointerEvents: 'none' }}>
                        {/* 채워진 핀 모양 배경 */}
                        <path
                           d="M16 1 C10 1 5 5.8 5 11.7 C5 18.3 12.4 24.9 15.3 27.2 C15.7 27.6 16.3 27.6 16.7 27.2 C19.6 24.9 27 18.3 27 11.7 C27 5.8 22 1 16 1 Z"
                           fill="#3b82f6"
                        />
                        {/* 핀 외곽선 */}
                        <path
                           d="M16 1 C10 1 5 5.8 5 11.7 C5 18.3 12.4 24.9 15.3 27.2 C15.7 27.6 16.3 27.6 16.7 27.2 C19.6 24.9 27 18.3 27 11.7 C27 5.8 22 1 16 1 Z"
                           fill="none"
                           stroke="#111827"
                           strokeWidth="2"
                        />
                     </svg>
                  )}
               </div>
            );
         })}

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
                        // 1. 웹소켓으로 말풍선 생성 전송
                        sendCanvasCommentCreate({
                           x: thread.x,
                           y: thread.y,
                           content: text,
                        });
                        // 2. 로컬 스레드에 댓글 추가 또는 제거
                        if (text.trim()) {
                           addComment(thread.id, text);
                        } else {
                           deleteCommentThread(thread.id);
                        }
                        setInlineInputThreadId(null);
                     }}
                     onCancel={() => {
                        deleteCommentThread(thread.id);
                        setInlineInputThreadId(null);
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
                        if (thread) {
                           const threadData = {
                              layer_comment_id: thread.layer_comment_id,
                              content: content,
                           };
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
                           });
                        }
                        // 로컬 상태 업데이트 제거 - 웹소켓 응답으로만 처리
                     }}
                     onClose={() => setActiveThreadId(null)}
                     onDelete={threadId => {
                        const thread = commentThreads.find(t => t.id === threadId);
                        if (thread) {
                           sendCanvasCommentDelete({
                              layer_comment_id: thread.layer_comment_id,
                           });
                        }
                     }}
                     onDeleteComment={(threadId, commentId) => {
                        const thread = commentThreads.find(t => t.id === threadId);
                        if (thread) {
                           const comment = thread.comments.find(c => c.id === commentId);
                           if (comment && comment.thread_id) {
                              sendCanvasCommentThreadDelete({
                                 layer_comment_id: thread.layer_comment_id,
                                 thread_id: comment.thread_id,
                              });
                           }
                        }
                     }}
                     onUpdateComment={(threadId, commentId, newText) => {
                        updateComment(threadId, commentId, newText);
                     }}
                  />
               );
            })()}
      </div>
   );
}
