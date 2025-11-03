import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Stage, Layer, Group, Image as KonvaImage, Line, Rect, Circle, Transformer, Path } from 'react-konva';
import testImgUrl from '../../assets/7.5M.jpg';
import penCursor from '../../assets/free-icon-pen-1250615.png';
import eraserCursor from '../../assets/free-icon-eraser-9294627.png';
import circleCursor from '../../assets/free-icon-circle-274355.png';
import rectCursor from '../../assets/free-icon-squares-14254310.png';
import DrawingToolbar from './DrawingToolbar.jsx';
import CommentPanel from './CommentPanel.jsx';
import InlineCommentInput from './InlineCommentInput.jsx';
import useDrawingStore from '../../store/drawingStore.js';

function useContainerSize() {
   const containerRef = useRef(null);
   const [size, setSize] = useState({ width: 800, height: 600 });

   useEffect(() => {
      function handleResize() {
         if (!containerRef.current) return;
         const { clientWidth, clientHeight } = containerRef.current;
         setSize({ width: clientWidth || 800, height: clientHeight || 600 });
      }
      handleResize();
      window.addEventListener('resize', handleResize);
      return () => window.removeEventListener('resize', handleResize);
   }, []);

   return { containerRef, ...size };
}

function useHTMLImage(src) {
   const [img, setImg] = useState(null);
   useEffect(() => {
      const image = new window.Image();
      image.crossOrigin = 'anonymous';
      image.src = src;
      image.onload = () => setImg(image);
      return () => setImg(null);
   }, [src]);
   return img;
}

function normalizeRect(r) {
   const x = r.width < 0 ? r.x + r.width : r.x;
   const y = r.height < 0 ? r.y + r.height : r.y;
   const width = r.width;
   const height = r.height;
   return { x, y, width, height };
}

export default function KonvaTest() {
   const { canvasId } = useParams();
   const API_URL = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || 'https://dev.ssafy-playcon.co.kr/';
   const { containerRef, width, height } = useContainerSize();
   const canvasImageUrl = useDrawingStore(state => state.canvasImageUrl);
   const imageUrl = canvasImageUrl || testImgUrl;
   const image = useHTMLImage(imageUrl);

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
   const addCommentThread = useDrawingStore(state => state.addCommentThread);
   const addComment = useDrawingStore(state => state.addComment);
   const deleteCommentThread = useDrawingStore(state => state.deleteCommentThread);
   const deleteComment = useDrawingStore(state => state.deleteComment);
   const updateComment = useDrawingStore(state => state.updateComment);
   const setActiveThreadId = useDrawingStore(state => state.setActiveThreadId);
   const setInlineInputThreadId = useDrawingStore(state => state.setInlineInputThreadId);
   const updateThreadPosition = useDrawingStore(state => state.updateThreadPosition);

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

   // Load canvas data (layers + objects) from backend when canvasId is present
   useEffect(() => {
      const idNum = Number(canvasId);
      if (!Number.isFinite(idNum)) return;

      const base = API_URL.endsWith('/') ? API_URL : API_URL + '/';
      const allUrl = `${base}canvas/${idNum}/all`;

      (async () => {
         try {
            const res = await fetch(allUrl, { method: 'GET', credentials: 'include' });
            if (!res.ok) {
               console.warn('[canvas all http error]', res.status);
               return;
            }
            const data = await res.json();
            // 1) background image by media_id if not set
            if (!useDrawingStore.getState().canvasImageUrl && Number.isFinite(Number(data?.media_id))) {
               try {
                  const mediaUrl = `${base}canvas/media/${Number(data.media_id)}`;
                  const mRes = await fetch(mediaUrl, { method: 'GET', credentials: 'include' });
                  if (mRes.ok) {
                     const m = await mRes.json();
                     const fileUrl = m?.file_url || m?.media_file?.file_url || m?.media?.file_url;
                     if (fileUrl) useDrawingStore.getState().setCanvasImageUrl(fileUrl);
                  }
               } catch (e) {
                  console.warn('[canvas media fetch error]', e);
               }
            }

            // 2) map layer objects -> shapes
            const toPoints = pts => {
               if (!Array.isArray(pts)) return [];
               const arr = [];
               for (const p of pts) {
                  const x = Number(p?.x);
                  const y = Number(p?.y);
                  if (Number.isFinite(x) && Number.isFinite(y)) {
                     arr.push(x, y);
                  }
               }
               return arr;
            };

            const shapesFromLayers = [];
            const layers = Array.isArray(data?.layers) ? data.layers : [];
            for (const layer of layers) {
               const objs = Array.isArray(layer?.objects) ? layer.objects : [];
               // sort by z_index asc
               objs.sort((a, b) => Number(a?.z_index || 0) - Number(b?.z_index || 0));
               for (const obj of objs) {
                  const type = String(obj?.object_type || '').toUpperCase();
                  const stroke = obj?.stroke || '#ff0000';
                  const strokeWidth = 4;
                  if (type === 'LINE' || type === 'PEN') {
                     shapesFromLayers.push({
                        id: `line_${obj.canvas_layer_object_id}`,
                        type: 'line',
                        tool: 'pen',
                        points: Array.isArray(obj?.points) ? toPoints(obj.points) : [],
                        stroke,
                        strokeWidth,
                        tension: 0,
                        lineCap: 'round',
                        lineJoin: 'round',
                        globalCompositeOperation: 'source-over',
                     });
                  } else if (type === 'RECTANGLE') {
                     shapesFromLayers.push({
                        id: `rect_${obj.canvas_layer_object_id}`,
                        type: 'rect',
                        x: Number(obj?.x) || 0,
                        y: Number(obj?.y) || 0,
                        width: Number(obj?.width) || 0,
                        height: Number(obj?.height) || 0,
                        stroke,
                        strokeWidth,
                     });
                  } else if (type === 'CIRCLE') {
                     shapesFromLayers.push({
                        id: `circle_${obj.canvas_layer_object_id}`,
                        type: 'circle',
                        x: Number(obj?.x) || 0,
                        y: Number(obj?.y) || 0,
                        radius: Number(obj?.radius) || 0,
                        stroke,
                        strokeWidth,
                     });
                  }
               }
            }

            // set into store
            setShapes(shapesFromLayers);
            addToHistory(shapesFromLayers);
            setTool('select');
         } catch (e) {
            console.warn('[canvas all fetch error]', e);
         }
      })();
   }, [canvasId, API_URL, addToHistory, setShapes, setTool]);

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
         };
         console.log('[DRAW:start]', { tool, start: pos, line });
         setShapes([...shapes, line]);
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
         const next = [...shapes];
         const last = next[next.length - 1];
         if (last && last.type === 'line') {
            last.points = [...last.points, pos.x, pos.y];
            console.log('[DRAW:update]', { tool, addedPoint: pos, totalPoints: last.points.length });
            setShapes(next);
         }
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
   };

   return (
      <div ref={containerRef} style={{ width: '100%', height: '100vh', position: 'relative', overflow: 'hidden' }}>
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
                       ? `url('${penCursor}') 0 32, crosshair`
                       : tool === 'eraser'
                         ? `url('${eraserCursor}') 16 16, crosshair`
                         : tool === 'rect'
                           ? `url('${rectCursor}') 8 8, crosshair`
                           : tool === 'circle'
                             ? `url('${circleCursor}') 8 8, crosshair`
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

                  {shapes.map(s => {
                     const isSelected = s.id === selectedId;
                     if (s.type === 'line') {
                        return (
                           <Line
                              key={s.id}
                              id={s.id}
                              points={s.points}
                              stroke={s.stroke}
                              strokeWidth={s.strokeWidth}
                              tension={s.tension}
                              lineCap={s.lineCap}
                              lineJoin={s.lineJoin}
                              globalCompositeOperation={s.globalCompositeOperation}
                              strokeScaleEnabled={false} // ★ NEW: 확대 시 선두께 고정
                              onClick={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    const newShapes = shapes.filter(shape => shape.id !== s.id);
                                    addToHistory(newShapes);
                                    console.log('[ERASER:delete]', { id: s.id });
                                 }
                              }}
                              onTap={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    const newShapes = shapes.filter(shape => shape.id !== s.id);
                                    addToHistory(newShapes);
                                    console.log('[ERASER:delete]', { id: s.id });
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
                              opacity={isSelected ? 0.7 : 1}
                              hitStrokeWidth={20}
                           />
                        );
                     }
                     if (s.type === 'rect') {
                        const norm = normalizeRect(s);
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
                                    const newShapes = shapes.filter(shape => shape.id !== s.id);
                                    addToHistory(newShapes);
                                    console.log('[ERASER:delete]', { id: s.id });
                                 }
                              }}
                              onTap={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    const newShapes = shapes.filter(shape => shape.id !== s.id);
                                    addToHistory(newShapes);
                                    console.log('[ERASER:delete]', { id: s.id });
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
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
                                    const newShapes = shapes.filter(shape => shape.id !== s.id);
                                    addToHistory(newShapes);
                                    console.log('[ERASER:delete]', { id: s.id });
                                 }
                              }}
                              onTap={() => {
                                 if (tool === 'select') setSelectedId(s.id);
                                 if (tool === 'eraser') {
                                    const newShapes = shapes.filter(shape => shape.id !== s.id);
                                    addToHistory(newShapes);
                                    console.log('[ERASER:delete]', { id: s.id });
                                 }
                              }}
                              draggable={tool === 'select' && isSelected}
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
         />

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
                        addComment(thread.id, text);
                        setInlineInputThreadId(null);
                        console.log('[COMMENT:inline-submit]', { threadId: thread.id, text });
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
                     onAddComment={addComment}
                     onClose={() => setActiveThreadId(null)}
                     onDelete={threadId => {
                        deleteCommentThread(threadId);
                        console.log('[COMMENT:delete]', { threadId });
                     }}
                     onDeleteComment={(threadId, commentId) => {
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
