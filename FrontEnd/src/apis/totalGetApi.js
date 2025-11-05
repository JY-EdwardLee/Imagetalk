import api from './Baseapi.js';

const QUERY_BASE_URL = '/api/query';

// 서버 응답을 프론트 표준 형태로 정규화
const normalizeUser = u => {
   if (!u) return null;
   const info = u.user_info || {};
   return {
      user_id: u.user_id ?? u.id ?? info.user_id ?? info.id,
      email: u.email ?? info.email ?? '',
      name: u.name ?? info.name ?? '',
      nickname: u.nickname ?? info.nickname ?? u.name ?? info.name ?? '',
      language: u.language ?? info.language ?? 'ko',
      profile_image: u.profile_image ?? u.avatarUrl ?? info.profile_image ?? info.avatarUrl ?? '',
      social_provider: u.social_provider ?? u.provider ?? info.social_provider ?? info.provider ?? '',
      created_at: u.created_at ?? info.created_at,
      updated_at: u.updated_at ?? info.updated_at,
   };
};

// User API
export const userApi = {
   // 기본 사용자 정보 조회
   getUser: async userId => {
      try {
         const { data } = await api.get(`${QUERY_BASE_URL}/users/${userId}`);
         return normalizeUser(data) || data;
      } catch (error) {
         console.error('사용자 정보 조회 API 오류:', error);
         throw error;
      }
   },

   // 사용자 정보 + 친구 목록 조회
   getUserWithFriends: async userId => {
      try {
         const { data } = await api.get(`${QUERY_BASE_URL}/users/${userId}/friends`);
         return data;
      } catch (error) {
         console.error('사용자 정보(친구 포함) 조회 API 오류:', error);
         throw error;
      }
   },

   // 사용자 프로젝트 목록 조회
   getUserProjects: async userId => {
      try {
         console.log('[totalGetApi.user.getUserProjects] userId:', userId);
         const response = await api.get(`${QUERY_BASE_URL}/users/${userId}/projects`);
         console.log('[totalGetApi.user.getUserProjects] response:', response);
         console.log('[totalGetApi.user.getUserProjects] response.data:', response.data);
         return response.data;
      } catch (error) {
         console.error('사용자 프로젝트 목록 조회 API 오류:', error);
         console.error('Error response:', error.response?.data);
         throw error;
      }
   },

   // 사용자 스케줄 목록 조회
   getUserSchedules: async userId => {
      try {
         const { data } = await api.get(`${QUERY_BASE_URL}/users/${userId}/schedules`);
         return data;
      } catch (error) {
         console.error('사용자 스케줄 목록 조회 API 오류:', error);
         throw error;
      }
   },

   // 받은 친구 요청 목록 조회
   getUserReceivedFriendRequests: async userId => {
      try {
         const { data } = await api.get(`${QUERY_BASE_URL}/users/${userId}/friend-requests/received`);
         return data;
      } catch (error) {
         console.error('받은 친구 요청 목록 조회 API 오류:', error);
         throw error;
      }
   },

   // 보낸 친구 요청 목록 조회
   getUserRequestedFriendRequests: async userId => {
      try {
         const { data } = await api.get(`${QUERY_BASE_URL}/users/${userId}/friend-requests/requested`);
         return data;
      } catch (error) {
         console.error('보낸 친구 요청 목록 조회 API 오류:', error);
         throw error;
      }
   },

   // 현재 사용자 정보 조회 (auth service에서 제공)
   getCurrentUser: async () => {
      try {
         const { data } = await api.get('/auth/users/me');
         return normalizeUser(data) || data;
      } catch (error) {
         console.error('현재 사용자 정보 조회 API 오류:', error);
         throw error;
      }
   },

   // 사용자 정보 조회 (친구 등) - auth service에서 제공
   getUserById: async userId => {
      try {
         const { data } = await api.get(`/auth/users/${encodeURIComponent(userId)}`);
         return normalizeUser(data) || data;
      } catch (error) {
         console.error('사용자 프로필 조회 API 오류:', error);
         throw error;
      }
   },
};

// Friend API
export const friendApi = {
   // 친구 정보 조회
   getFriend: friendId => api.get(`${QUERY_BASE_URL}/friends/${friendId}`),
};

// Schedule API
export const scheduleApi = {
   // 스케줄 정보 조회
   getSchedule: scheduleId => api.get(`${QUERY_BASE_URL}/schedules/${scheduleId}`),

   // 스케줄 + 참석자 목록 조회
   getScheduleWithAttendees: scheduleId => api.get(`${QUERY_BASE_URL}/schedules/${scheduleId}/users`),
};

// Project API
export const projectApi = {
   // 프로젝트 정보 조회
   getProject: projectId => api.get(`${QUERY_BASE_URL}/projects/${projectId}`),

   // 프로젝트 + 멤버 목록 조회
   getProjectMembers: projectId => api.get(`${QUERY_BASE_URL}/projects/${projectId}/members`),

   // 프로젝트 + 메시지 목록 조회
   getProjectMessages: projectId => api.get(`${QUERY_BASE_URL}/projects/${projectId}/messages`),

   // 프로젝트 + 스케줄 목록 조회
   getProjectSchedules: projectId => api.get(`${QUERY_BASE_URL}/projects/${projectId}/schedules`),
};

// Message API
export const messageApi = {
   // 메시지 정보 조회
   getMessage: messageId => api.get(`${QUERY_BASE_URL}/messages/${messageId}`),
};

// Media API
export const mediaApi = {
   // 미디어 파일 정보 조회
   getMedia: mediaId => api.get(`${QUERY_BASE_URL}/medias/${mediaId}`),

   // 미디어 파일 + 캔버스 룸 정보 조회
   getMediaWithCanvasRoom: mediaId => api.get(`${QUERY_BASE_URL}/medias/${mediaId}/canvas_room`),
};

// Canvas API
export const canvasApi = {
   // 캔버스 룸 정보 조회
   getCanvas: canvasId => api.get(`${QUERY_BASE_URL}/canvas/${canvasId}`),

   // 캔버스 룸 + 레이어 정보 조회
   getCanvasWithLayers: canvasId => api.get(`${QUERY_BASE_URL}/canvas/${canvasId}/layers`),
};

// 통합 API 객체
const totalGetApi = {
   user: userApi,
   friend: friendApi,
   schedule: scheduleApi,
   project: projectApi,
   message: messageApi,
   media: mediaApi,
   canvas: canvasApi,
};

export default totalGetApi;
