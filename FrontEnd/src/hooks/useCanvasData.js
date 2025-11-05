import { useEffect } from 'react';
import { getCanvasAllData } from '../apis/canvasApi';
import totalGetApi from '../apis/totalGetApi';
import { mapLayersToShapes } from '../utils/canvasUtils';
import useDrawingStore from '../store/drawingStore';

export const useCanvasData = (canvasId, setShapes, addToHistory, setTool) => {
   // Load canvas data (layers + objects) from backend when canvasId is present
   useEffect(() => {
      const idNum = Number(canvasId);
      if (!Number.isFinite(idNum)) return;

      (async () => {
         try {
            // 1단계: query-service로 기본 정보 조회
            const canvasInfo = await totalGetApi.canvas.getCanvasWithLayers(idNum);
            
            // 2단계: 배경 이미지 정보 조회 (query-service)
            if (!useDrawingStore.getState().canvasImageUrl && Number.isFinite(Number(canvasInfo?.media_id))) {
               try {
                  const mediaInfo = await totalGetApi.media.getMedia(Number(canvasInfo.media_id));
                  const fileUrl = mediaInfo?.file_url || mediaInfo?.media_file?.file_url || mediaInfo?.media?.file_url;
                  if (fileUrl) useDrawingStore.getState().setCanvasImageUrl(fileUrl);
               } catch (e) {
                  console.warn('[canvas media fetch error]', e);
               }
            }

            // 3단계: 실시간 편집을 위해 chat-producer로 상세 데이터 호출
            const data = await getCanvasAllData(idNum);
            
            // 4) map layer objects -> shapes
            const shapesFromLayers = mapLayersToShapes(data);

            // set into store
            setShapes(shapesFromLayers);
            addToHistory(shapesFromLayers);
            setTool('select');
         } catch (e) {
            console.warn('[canvas all fetch error]', e);
            // 에러 발생 시 빈 배열로 설정하여 오류 방지
            setShapes([]);
            addToHistory([]);
            setTool('select');
         }
      })();
   }, [canvasId, addToHistory, setShapes, setTool]);
};
