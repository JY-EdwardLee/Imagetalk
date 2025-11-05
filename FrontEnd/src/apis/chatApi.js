// Chat REST API module (axios-based)
// Uses shared axios instance configured in Baseapi.js
import api from './Baseapi';

export async function getMessages(projectId) {
  const pid = Number(projectId);
  if (!Number.isFinite(pid)) throw new Error('getMessages requires valid projectId');
  const res = await api.get(`/chat/projects/${pid}/messages`);
  return res.data;
}

export async function getMembers(projectId) {
  const pid = Number(projectId);
  if (!Number.isFinite(pid)) throw new Error('getMembers requires valid projectId');
  const res = await api.get(`/chat/projects/${pid}/members`);
  return res.data;
}

export async function ensureDirectChat(myUserId, friendId) {
  const uid = Number(myUserId);
  const fid = Number(friendId);
  if (!Number.isFinite(uid) || !Number.isFinite(fid)) throw new Error('ensureDirectChat requires user ids');
  const res = await api.post(`/chat/direct-chat`, null, { params: { user_id: uid, friend_id: fid } });
  return res.data;
}

export async function listMyProjects(myUserId) {
  const uid = Number(myUserId);
  if (!Number.isFinite(uid)) throw new Error('listMyProjects requires valid user id');
  
  console.log('🚀 API 호출 시작 - listMyProjects');
  console.log('📍 요청 URL:', `/api/query/users/${uid}/projects`);
  console.log('🆔 사용자 ID:', uid);
  
  try {
    const res = await api.get(`/api/query/users/${uid}/projects`);
    console.log('✅ API 응답 성공:', res);
    console.log('📊 응답 데이터:', res.data);
    return res.data;
  } catch (error) {
    console.error('❌ API 호출 실패:', error);
    console.error('🔍 에러 상세:', error.response?.data || error.message);
    throw error;
  }
}

// Backward-compatible alias for legacy code
export async function fetchProjects(user_id) {
  return listMyProjects(user_id);
}

export async function createCanvas({ userId, mediaId, projectId }) {
  const uid = Number(userId);
  const mid = Number(mediaId);
  const pid = Number(projectId);
  if (!Number.isFinite(uid) || !Number.isFinite(mid) || !Number.isFinite(pid)) throw new Error('createCanvas requires userId, mediaId, projectId');
  const res = await api.post(`/canvas/create`, { media_id: mid, project_id: pid }, { params: { user_id: uid } });
  return res.data;
}

