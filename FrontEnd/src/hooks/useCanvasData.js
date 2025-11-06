import { useEffect } from 'react';
import { mapLayersToShapes } from '../utils/canvasUtils';
import { buildImageUrl } from '../utils/chatUtils';
import { getCanvasWithLayers, getCanvasRoom } from '../apis/canvasApi';

export const useCanvasData = (canvasId, setShapes, addToHistory, setTool, setCanvasImageUrl, setLayers, setCurrentLayerId, myUserId) => {
   // Load canvas data (layers + objects) from backend when canvasId is present
   useEffect(() => {
      const idNum = Number(canvasId);
      if (!Number.isFinite(idNum)) return;

      (async () => {
         try {
            console.log('🔍 캔버스 데이터 로딩 시작:', { canvasId: idNum });

            // 1. 캔버스 기본 정보 조회 (file_url 포함)
            const canvasResponse = await getCanvasRoom(idNum);
            const canvasInfo = canvasResponse.data;
            console.log('✅ 캔버스 기본 정보 로딩 완료:', canvasInfo);

            // 2. 캔버스 레이어와 객체 데이터 조회
            const layersResponse = await getCanvasWithLayers(idNum);
            const canvasData = layersResponse.data;
            console.log('✅ 캔버스 레이어 데이터 로딩 완료:', canvasData);

            // 3. 이미지 URL 설정 (채팅과 동일한 방식 사용)
            if (canvasInfo.file_url) {
               // 채팅에서 사용하는 buildImageUrl 함수와 동일한 방식
               const mediaBase = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr/api';
               const imageUrl = buildImageUrl(canvasInfo.creator_id, canvasInfo.file_url, mediaBase);
               
               console.log('🖼️ 캔버스 이미지 URL 설정:', imageUrl);
               setCanvasImageUrl(imageUrl);
            } else {
               console.warn('⚠️ 캔버스에 file_url 없음:', canvasInfo);
               setCanvasImageUrl(null);
            }

            // map layer objects -> shapes
            const shapesFromLayers = mapLayersToShapes(canvasData);
            console.log('✅ 변환된 shapes:', shapesFromLayers);

            // set into store
            setShapes(shapesFromLayers);
            addToHistory(shapesFromLayers);
            setTool('select');
            
            // 레이어 정보 저장
            if (canvasData.layers) {
               setLayers(canvasData.layers);
               // 내 레이어 ID 설정
               const myLayerId = canvasData.layers.find(layer => layer.user_id === myUserId)?.canvas_layer_id || 1;
               setCurrentLayerId(myLayerId);
               console.log('✅ 내 레이어 ID 설정:', myLayerId);
            }
         } catch (e) {
            console.error('❌ [canvas all fetch error]', e);
            // 에러 발생 시 빈 배열로 설정하여 오류 방지
            setShapes([]);
            addToHistory([]);
            setTool('select');
            // 에러 시 이미지 URL도 초기화
            setCanvasImageUrl(null);
            // 에러 시 레이어 정보도 초기화
            setLayers([]);
            setCurrentLayerId(1);
         }
      })();
   }, [canvasId, addToHistory, setShapes, setTool, setCanvasImageUrl, setLayers, setCurrentLayerId, myUserId]);
};
