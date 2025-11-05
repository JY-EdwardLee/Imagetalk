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
  
  const res = await api.get(`/query/users/${uid}/projects`);
  return res.data;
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

// 사용자 정보 관련 API
export async function getUserInfo(userId) {
  const uid = Number(userId);
  if (!Number.isFinite(uid)) throw new Error('getUserInfo requires valid user id');
  const res = await api.get(`/query/users/${uid}`);
  return res.data;
}

export async function updateUserInfo(userId, updateData) {
  const uid = Number(userId);
  if (!Number.isFinite(uid)) throw new Error('updateUserInfo requires valid user id');
  const res = await api.put(`/query/users/${uid}`, updateData);
  return res.data;
}

export async function getFriends(userId) {
  const uid = Number(userId);
  if (!Number.isFinite(uid)) throw new Error('getFriends requires valid user id');
  const res = await api.get(`/query/users/${uid}/friends`);
  return res.data;
}

