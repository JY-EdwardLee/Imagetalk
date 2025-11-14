// Canvas API 모듈 - 백엔드 API와 동기화
import api from './Baseapi';
import totalGetApi from './totalGetApi';

// 캔버스 방 생성 (chat-producer 사용)
export async function createCanvasRoom({ mediaId, projectId, userId }) {
   const response = await api.post(
      '/canvas/create',
      {
         media_id: mediaId,
         project_id: projectId,
      },
      {
         params: { user_id: userId },
      },
   );
   return response.data;
}

// 캔버스 방 정보 조회 (query_service 사용)
export async function getCanvasRoom(canvasId) {
   return await totalGetApi.canvas.getCanvas(canvasId);
}

// 캔버스 레이어와 모든 데이터 조회 (query_service 사용)
export async function getCanvasWithLayers(canvasId) {
   return await totalGetApi.canvas.getCanvasWithLayers(canvasId);
}

// 프로젝트의 모든 미디어 파일 목록 조회 (chat-producer 사용)
export async function getProjectMediaFiles(projectId) {
   const response = await api.get(`/canvas/projects/${projectId}/media`);
   return response.data;
}

// 미디어 파일 정보 조회 (chat-producer 사용)
export async function getMediaFile(mediaId) {
   const response = await api.get(`/canvas/media/${mediaId}`);
   return response.data;
}

// 캔버스의 모든 데이터 조회 (레이어 + 객체) - chat-producer 사용 (실시간 편집용)
export async function getCanvasAllData(canvasId) {
   const response = await api.get(`/canvas/${canvasId}/all`);
   return response.data;
}

// 레이어 표시/숨김 토글 (chat-producer 사용)
export async function toggleLayerVisibility(layerId, isVisible) {
   const response = await api.put(`/canvas/layers/${layerId}/toggle`, {
      is_visible: isVisible,
   });
   return response.data;
}

// 레이어 객체 목록 조회 (chat-producer 사용)
export async function getLayerObjects(layerId) {
   const response = await api.get(`/canvas/layers/${layerId}/objects`);
   return response.data;
}

// 레이어 객체 생성 (chat-producer 사용)
export async function createLayerObject(layerId, objectData) {
   const response = await api.post(`/canvas/layers/${layerId}/objects`, objectData);
   return response.data;
}

// 레이어 객체 수정 (chat-producer 사용)
export async function updateLayerObject(objectId, objectData) {
   const response = await api.put(`/canvas/objects/${objectId}`, objectData);
   return response.data;
}

// 레이어 객체 삭제 (chat-producer 사용)
export async function deleteLayerObject(objectId) {
   const response = await api.delete(`/canvas/objects/${objectId}`);
   return response.data;
}

// Redis에서 캔버스 객체 조회 (테스트용 - chat-producer 사용)
export async function getCanvasRedisObjects(canvasId, layerId = null) {
   const params = layerId ? { layer_id: layerId } : {};
   const response = await api.get(`/canvas/${canvasId}/redis`, { params });
   return response.data;
}

// MySQL에서 캔버스 객체 조회 (테스트용 - chat-producer 사용)
export async function getCanvasMysqlObjects(canvasId, layerId = null) {
   const params = layerId ? { layer_id: layerId } : {};
   const response = await api.get(`/canvas/${canvasId}/mysql`, { params });
   return response.data;
}

// 캔버스 합성 이미지 생성 (base64 반환)
export async function compositeCanvasImage(canvasId, payload) {
   const response = await api.post(`/canvas/${canvasId}/composite`, payload);
   return response.data;
}

// ================================
// 말풍선(쓰레드와 댓글) 관련 API
// ================================

// 말풍선 생성 (첫 댓글 포함) - 웹소켓 이벤트로 처리
// 이 함수는 직접 호출하지 않고 socket.io 이벤트를 사용합니다

// 기존 말풍선에 댓글 추가 - 웹소켓 이벤트로 처리
// 이 함수는 직접 호출하지 않고 socket.io 이벤트를 사용합니다

// 말풍선 삭제 - 웹소켓 이벤트로 처리
// 이 함수는 직접 호출하지 않고 socket.io 이벤트를 사용합니다

// 말풍선 댓글 삭제 - 웹소켓 이벤트로 처리
// 이 함수는 직접 호출하지 않고 socket.io 이벤트를 사용합니다

// 북마크 추가
export async function addBookmark(userId, mediaId) {
   const response = await api.post(`/bookmarks/`, { user_id: userId, media_id: mediaId });
   return response.data;
}

// 북마크 삭제
export async function removeBookmark(bookmarkId) {
   const response = await api.delete(`/bookmarks/${bookmarkId}`);
   return response.data;
}
