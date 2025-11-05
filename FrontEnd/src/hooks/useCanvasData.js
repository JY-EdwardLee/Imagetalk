import { useEffect } from 'react';
import { getCanvasAllData } from '../apis/canvasApi';
import { mapLayersToShapes } from '../utils/canvasUtils';

export const useCanvasData = (canvasId, setShapes, addToHistory, setTool) => {
   // Load canvas data (layers + objects) from backend when canvasId is present
   useEffect(() => {
      const idNum = Number(canvasId);
      if (!Number.isFinite(idNum)) return;

      (async () => {
         try {
            console.log('🔍 캔버스 데이터 로딩 시작:', { canvasId: idNum });
            
            // query-service 대신 chat-producer로만 데이터 로드
            const data = await getCanvasAllData(idNum);
            console.log('✅ 캔버스 상세 데이터:', data);
            
            // map layer objects -> shapes
            const shapesFromLayers = mapLayersToShapes(data);
            console.log('✅ 변환된 shapes:', shapesFromLayers);

            // set into store
            setShapes(shapesFromLayers);
            addToHistory(shapesFromLayers);
            setTool('select');
         } catch (e) {
            console.error('❌ [canvas all fetch error]', e);
            // 에러 발생 시 빈 배열로 설정하여 오류 방지
            setShapes([]);
            addToHistory([]);
            setTool('select');
         }
      })();
   }, [canvasId, addToHistory, setShapes, setTool]);
};
