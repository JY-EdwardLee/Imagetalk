// Chat REST API module (axios-based)
// Uses shared axios instance configured in Baseapi.js
import api from './Baseapi';
import totalGetApi from './totalGetApi';

export async function getMessages(projectId, cursorCreatedAt = null, cursorMessageId = null) {
   const pid = Number(projectId);
   if (!Number.isFinite(pid)) throw new Error('getMessages requires valid projectId');
   const { data } = await totalGetApi.project.getProjectMessages(pid, cursorCreatedAt, cursorMessageId);
   return data;
}

// 강퇴 API
// DELETE /chat/projects/{project_id}/members/{user_id}
export async function kickMember(projectId, userId) {
   const pid = Number(projectId);
   const uid = Number(userId);
   if (!Number.isFinite(pid)) throw new Error('kickMember requires valid project id');
   if (!Number.isFinite(uid)) throw new Error('kickMember requires valid user id');
   try {
      const response = await api.delete(`/chat/projects/${pid}/members/${uid}`);
      return response.data;
   } catch (error) {
      console.error('강퇴 실패:', error.response?.data || error.message);
      throw error;
   }
}

export async function getMembers(projectId) {
   console.log('[getMembers] projectId:', projectId, typeof projectId);
   const pid = Number(projectId);
   console.log('[getMembers] pid after Number():', pid, typeof pid);
   if (!Number.isFinite(pid)) throw new Error('getMembers requires valid projectId');
   const { data } = await totalGetApi.project.getProjectMembers(pid);
   return data;
}

export async function createProject(userId, payload) {
   const uid = Number(userId);
   if (!Number.isFinite(uid)) throw new Error('createProject requires valid user id');
   const { data } = await api.post('/chat/group-chat', payload, {
      params: { user_id: uid },
   });
   return data;
}

export async function ensureDirectChat(myUserId, friendId) {
   const uid = Number(myUserId);
   const fid = Number(friendId);
   if (!Number.isFinite(uid) || !Number.isFinite(fid)) throw new Error('ensureDirectChat requires user ids');
   const res = await api.post(`/chat/direct-chat`, null, {
      params: { user_id: uid, friend_id: fid },
   });
   return res.data;
}

// Fetch chat list (projects + DMs) for current user
// Response shape: { user_id, projects: [...], total_count }
export async function listMyChats(myUserId) {
   const uid = Number(myUserId);
   if (!Number.isFinite(uid)) throw new Error('listMyChats requires valid user id');
   const response = await totalGetApi.user.getUserProjects(uid);
   return response?.data || response;
}

// Backward-compatible aliases
export async function listMyProjects(user_id) {
   return listMyChats(user_id);
}

export async function fetchProjects(user_id) {
   return listMyChats(user_id);
}

export async function createCanvas({ userId, mediaId, projectId }) {
   const uid = Number(userId);
   const mid = Number(mediaId);
   const pid = Number(projectId);
   if (!Number.isFinite(uid) || !Number.isFinite(mid) || !Number.isFinite(pid))
      throw new Error('createCanvas requires userId, mediaId, projectId');

   try {
      const res = await api.post(`/canvas/create`, { media_id: mid, project_id: pid }, { params: { user_id: uid } });

      // 응답이 JSON인지 확인
      if (typeof res.data === 'string' && res.data.trim().startsWith('<!doctype')) {
         throw new Error('Server returned HTML instead of JSON - check API endpoint');
      }

      return res.data;
   } catch (error) {
      console.error('Canvas creation API error:', error);
      console.error('Request URL:', `/canvas/create?user_id=${uid}`);
      console.error('Request data:', { media_id: mid, project_id: pid });
      throw error;
   }
}

// Note: For user info, prefer totalGetApi.user.getUser(userId)
// Kept for backward compatibility; consider migrating callers to totalGetApi
export async function getUserInfo(userId) {
   const uid = Number(userId);
   if (!Number.isFinite(uid)) throw new Error('getUserInfo requires valid user id');
   const { data } = await totalGetApi.user.getUser(uid);
   return data;
}

export async function updateUserInfo(userId, updateData) {
   const uid = Number(userId);
   if (!Number.isFinite(uid)) throw new Error('updateUserInfo requires valid user id');
   const res = await api.put(`/query/users/${uid}`, updateData);
   return res.data;
}

// Note: For friends, prefer totalGetApi.user.getUserWithFriends(userId)
// Kept for backward compatibility; consider migrating callers to totalGetApi
export async function getFriends(userId) {
   const uid = Number(userId);
   if (!Number.isFinite(uid)) throw new Error('getFriends requires valid user id');
   const { data } = await totalGetApi.user.getUserWithFriends(uid);
   return data;
}

export async function leaveProject(userId, projectId) {
   const pid = Number(projectId);
   if (!Number.isFinite(pid)) throw new Error('leaveProject requires valid project id');

   try {
      // 새로운 API 엔드포인트: DELETE /api/chat/projects/{project_id}/leave
      // JWT 토큰은 쿠키에서 자동으로 전송됨 (credentials: 'include')
      const response = await api.delete(`/chat/projects/${pid}/leave`);
      console.log('방 나가기 성공:', response.data);
      return response.data;
   } catch (error) {
      console.error('방 나가기 실패:', error.response?.data || error.message);
      throw error;
   }
}

// AI 일정 생성 API
// POST /ai/schedule_ai with payload { project_id, user_id, dialogue: [{ sender_id, content, created_at }] }
export async function createScheduleAI(payload) {
   if (!payload || typeof payload !== 'object') {
      throw new Error('createScheduleAI requires payload object');
   }
   const { project_id, user_id, dialogue } = payload;
   const pid = Number(project_id);
   const uid = Number(user_id);
   if (!Number.isFinite(pid) || !Number.isFinite(uid)) {
      throw new Error('createScheduleAI requires numeric project_id and user_id');
   }
   if (!Array.isArray(dialogue)) {
      throw new Error('createScheduleAI requires dialogue array');
   }
   const res = await api.post('/ai/schedule_ai', payload);
   return res.data;
}

// 프로젝트 초대 API
// POST /chat/projects/{project_id}/invite with payload { user_email }
export async function inviteUserToProject(projectId, userEmail) {
   const pid = Number(projectId);
   if (!Number.isFinite(pid)) throw new Error('inviteUserToProject requires valid project id');

   if (!userEmail || typeof userEmail !== 'string') throw new Error('inviteUserToProject requires valid user email');

   try {
      const response = await api.post(`/chat/projects/${pid}/invite`, {
         user_email: userEmail,
      });
      console.log('사용자 초대 성공:', response.data);
      return response.data;
   } catch (error) {
      console.error('사용자 초대 실패:', error.response?.data || error.message);
      throw error;
   }
}

// 방장 위임 API
// POST /chat/projects/{project_id}/transfer-ownership with payload { new_owner_id }
export async function transferOwnership(projectId, newOwnerId) {
   const pid = Number(projectId);
   const uid = Number(newOwnerId);
   if (!Number.isFinite(pid)) throw new Error('transferOwnership requires valid project id');
   if (!Number.isFinite(uid)) throw new Error('transferOwnership requires valid new owner id');

   try {
      const response = await api.post(`/chat/projects/${pid}/transfer-ownership`, {
         new_owner_id: uid,
      });
      return response.data;
   } catch (error) {
      console.error('방장 위임 실패:', error.response?.data || error.message);
      throw error;
   }
}

// 이미지 업로드 API
// POST /media/producer/message/ with multipart payload { media_file, project_id, uploader_id }
export async function uploadImage(mediaFile, projectId, uploaderId) {
   if (!mediaFile) throw new Error('uploadImage requires media file');

   const pid = Number(projectId);
   const uid = Number(uploaderId);
   if (!Number.isFinite(pid)) throw new Error('uploadImage requires valid project id');
   if (!Number.isFinite(uid)) throw new Error('uploadImage requires valid uploader id');

   const formData = new FormData();
   formData.append('media_file', mediaFile);
   formData.append('project_id', String(pid));
   formData.append('uploader_id', String(uid));

   const res = await api.post('/media/producer/message/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
   });
   return res.data;
}
