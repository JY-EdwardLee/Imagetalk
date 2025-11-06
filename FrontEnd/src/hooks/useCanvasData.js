import { useEffect } from 'react';
import { mapLayersToShapes } from '../utils/canvasUtils';
import { getCanvasWithLayers, getMediaFile } from '../apis/canvasApi';

export const useCanvasData = (canvasId, setShapes, addToHistory, setTool, setCanvasImageUrl) => {
   // Load canvas data (layers + objects) from backend when canvasId is present
   useEffect(() => {
      const idNum = Number(canvasId);
      if (!Number.isFinite(idNum)) return;

      (async () => {
         try {
            console.log('🔍 캔버스 데이터 로딩 시작:', { canvasId: idNum });

            // API 호출로 캔버스 전체 데이터 조회
            const response = await getCanvasWithLayers(idNum);
            const canvasData = response.data;
            console.log('✅ 캔버스 데이터 로딩 완료:', canvasData);

            // 미디어 파일 정보 조회 (media_id로 미디어 파일 상세 정보 가져오기)
            if (canvasData.media_id) {
               try {
                  const mediaResponse = await getMediaFile(canvasData.media_id);
                  const mediaData = mediaResponse.data;
                  console.log('✅ 미디어 파일 정보 로딩 완료:', mediaData);

                  // 이미지 URL 설정
                  if (mediaData.file_url) {
                     // media-producer 응답 형식: "/media/1/filename.png"
                     // 실제 서버 URL로 변환 필요
                     const imageUrl = mediaData.file_url.startsWith('http') 
                        ? mediaData.file_url 
                        : `${import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr/api'}${mediaData.file_url}`;
                     
                     console.log('🖼️ 캔버스 이미지 URL 설정:', imageUrl);
                     setCanvasImageUrl(imageUrl);
                  } else {
                     console.warn('⚠️ 미디어 파일 URL 없음:', mediaData);
                  }
               } catch (mediaError) {
                  console.error('❌ 미디어 파일 정보 조회 실패:', mediaError);
               }
            } else {
               console.warn('⚠️ 캔버스에 media_id 없음:', canvasData);
            }

            // map layer objects -> shapes
            const shapesFromLayers = mapLayersToShapes(canvasData);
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
            // 에러 시 이미지 URL도 초기화
            setCanvasImageUrl(null);
         }
      })();
   }, [canvasId, addToHistory, setShapes, setTool, setCanvasImageUrl]);
};
