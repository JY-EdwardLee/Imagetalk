import { useState, useCallback } from 'react';

export default function useDrawingHandlers({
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
   setSelectedId,
   strokeColor,
   strokeWidth,
   currentLayerId,
   draftShape,
   isDrawing,
   sendCanvasUpdate,
   CANVAS_W,
   CANVAS_H,
}) {
   const [isPanning, setIsPanning] = useState(false);
   const [panStart, setPanStart] = useState({ x: 0, y: 0 });

   const handleMouseUp = useCallback(() => {
      if (tool === 'hand' && isPanning) {
         setIsPanning(false);
         return;
      }

      if (!isDrawing) return;

      if (draftShape) {
         const finalized = { ...draftShape };
         setDraftShape(null);
         sendCanvasUpdate([finalized]);
      }

      setIsDrawing(false);
      setDraftShape(null);
   }, [tool, isPanning, isDrawing, draftShape, sendCanvasUpdate, setDraftShape, setIsDrawing]);

   const handleMouseDown = useCallback(
      e => {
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
               }
               setInlineInputThreadId(null);
            }
         }

         if (tool === 'eraser') return;

         const pos = getPointerPos();
         if (pos.x < 0 || pos.x > CANVAS_W || pos.y < 0 || pos.y > CANVAS_H) return;

         if (tool === 'pen') {
            setDraftShape({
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
               layerId: currentLayerId,
            });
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
               layerId: currentLayerId,
            });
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
               layerId: currentLayerId,
            });
         }
         setIsDrawing(true);
      },
      [
         image,
         tool,
         stageRef,
         canvasX,
         canvasY,
         getPointerPos,
         CANVAS_W,
         CANVAS_H,
         addCommentThread,
         setInlineInputThreadId,
         setTool,
         setSelectedId,
         activeThreadId,
         setActiveThreadId,
         inlineInputThreadId,
         commentThreads,
         deleteCommentThread,
         setDraftShape,
         strokeColor,
         strokeWidth,
         currentLayerId,
         setIsDrawing,
      ],
   );

   const handleMouseMove = useCallback(() => {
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
      if (tool === 'pen' && draftShape && draftShape.type === 'line') {
         const nextPoints = [...(draftShape.points || []), pos.x, pos.y];
         setDraftShape({ ...draftShape, points: nextPoints });
      } else if (tool === 'rect' && draftShape) {
         const w = pos.x - draftShape.x;
         const h = pos.y - draftShape.y;
         setDraftShape({ ...draftShape, width: w, height: h });
      } else if (tool === 'circle' && draftShape) {
         const dx = pos.x - draftShape.startX;
         const dy = pos.y - draftShape.startY;
         const r = Math.sqrt(dx * dx + dy * dy) / 2;
         const centerX = (draftShape.startX + pos.x) / 2;
         const centerY = (draftShape.startY + pos.y) / 2;
         setDraftShape({ ...draftShape, x: centerX, y: centerY, radius: r });
      }
   }, [
      tool,
      isPanning,
      stageRef,
      panStart,
      width,
      height,
      canvasScale,
      setCanvasPosition,
      isDrawing,
      getPointerPos,
      CANVAS_W,
      CANVAS_H,
      handleMouseUp,
      draftShape,
      setDraftShape,
   ]);

   return {
      handleMouseDown,
      handleMouseMove,
      handleMouseUp,
      isPanning,
   };
}
