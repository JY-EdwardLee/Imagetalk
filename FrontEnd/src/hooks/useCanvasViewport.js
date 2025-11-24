import { useMemo, useCallback } from 'react';

export const CANVAS_W = 1024;
export const CANVAS_H = 768;

export default function useCanvasViewport({
   width,
   height,
   image,
   canvasScale,
   canvasX,
   canvasY,
   setCanvasScale,
   setCanvasPosition,
   stageRef,
}) {
   const scale = useMemo(() => {
      if (!width || !height) {
         return 1;
      }
      return Math.min(width / CANVAS_W || 1, height / CANVAS_H || 1) || 1;
   }, [width, height]);

   const offsetX = useMemo(() => (width - CANVAS_W * scale) / 2, [width, scale]);
   const offsetY = useMemo(() => (height - CANVAS_H * scale) / 2, [height, scale]);

   const imgFitScale = useMemo(() => {
      if (!image) return 1;
      return Math.min(CANVAS_W / image.width, CANVAS_H / image.height);
   }, [image]);

   const baseDisplayW = useMemo(() => (image ? image.width * imgFitScale : 0), [image, imgFitScale]);
   const baseDisplayH = useMemo(() => (image ? image.height * imgFitScale : 0), [image, imgFitScale]);

   const MAX_CANVAS_SCALE = useMemo(() => {
      if (!image || baseDisplayW === 0 || baseDisplayH === 0) return 3;
      const dpr = window.devicePixelRatio || 1;
      const maxScaleW = (image.width * dpr) / baseDisplayW;
      const maxScaleH = (image.height * dpr) / baseDisplayH;
      return Math.max(1, Math.min(maxScaleW, maxScaleH));
   }, [image, baseDisplayW, baseDisplayH]);

   const handleWheel = useCallback(
      e => {
         e.evt.preventDefault();
         const stage = stageRef?.current;
         if (!stage) return;

         const oldScale = canvasScale;
         const pointer = stage.getPointerPosition();
         if (!pointer) return;

         const mousePointTo = {
            x: (pointer.x - canvasX) / oldScale,
            y: (pointer.y - canvasY) / oldScale,
         };

         const scaleBy = 1.1;
         const newScale = e.evt.deltaY < 0 ? oldScale * scaleBy : oldScale / scaleBy;
         const clampedScale = Math.max(1, Math.min(MAX_CANVAS_SCALE, newScale));

         let newX = pointer.x - mousePointTo.x * clampedScale;
         let newY = pointer.y - mousePointTo.y * clampedScale;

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
      },
      [canvasScale, canvasX, canvasY, height, stageRef, width, setCanvasPosition, setCanvasScale, MAX_CANVAS_SCALE],
   );

   const getPointerPos = useCallback(() => {
      const stage = stageRef?.current;
      if (!stage) return { x: 0, y: 0 };
      const pointer = stage.getPointerPosition();
      if (!pointer) return { x: 0, y: 0 };

      const adjustedX = (pointer.x - canvasX) / canvasScale;
      const adjustedY = (pointer.y - canvasY) / canvasScale;

      const rawX = (adjustedX - offsetX) / scale;
      const rawY = (adjustedY - offsetY) / scale;

      return {
         x: Math.max(0, Math.min(CANVAS_W, rawX)),
         y: Math.max(0, Math.min(CANVAS_H, rawY)),
      };
   }, [stageRef, canvasX, canvasY, canvasScale, offsetX, offsetY, scale]);

   return {
      scale,
      offsetX,
      offsetY,
      handleWheel,
      getPointerPos,
      imgFitScale,
   };
}
