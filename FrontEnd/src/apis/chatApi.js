// Chat REST API module (axios-based)
// Uses shared axios instance configured in Baseapi.js
import api from "./Baseapi";
import totalGetApi from "./totalGetApi";

export async function getMessages(projectId) {
  const pid = Number(projectId);
  if (!Number.isFinite(pid))
    throw new Error("getMessages requires valid projectId");
  const { data } = await totalGetApi.project.getProjectMessages(pid);
  return data;
}

export async function getMembers(projectId) {
  console.log("[getMembers] projectId:", projectId, typeof projectId);
  const pid = Number(projectId);
  console.log("[getMembers] pid after Number():", pid, typeof pid);
  if (!Number.isFinite(pid))
    throw new Error("getMembers requires valid projectId");
  const { data } = await totalGetApi.project.getProjectMembers(pid);
  return data;
}

export async function createProject(userId, payload) {
  const uid = Number(userId);
  if (!Number.isFinite(uid))
    throw new Error("createProject requires valid user id");
  const { data } = await api.post("/chat/group-chat", payload, {
    params: { user_id: uid },
  });
  return data;
}

export async function ensureDirectChat(myUserId, friendId) {
  const uid = Number(myUserId);
  const fid = Number(friendId);
  if (!Number.isFinite(uid) || !Number.isFinite(fid))
    throw new Error("ensureDirectChat requires user ids");
  const res = await api.post(`/chat/direct-chat`, null, {
    params: { user_id: uid, friend_id: fid },
  });
  return res.data;
}

// Fetch chat list (projects + DMs) for current user
// Response shape: { user_id, projects: [...], total_count }
export async function listMyChats(myUserId) {
  const uid = Number(myUserId);
  if (!Number.isFinite(uid))
    throw new Error("listMyChats requires valid user id");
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
    throw new Error("createCanvas requires userId, mediaId, projectId");

  try {
    const res = await api.post(
      `/canvas/create`,
      { media_id: mid, project_id: pid },
      { params: { user_id: uid } },
    );

    // 응답이 JSON인지 확인
    if (
      typeof res.data === "string" &&
      res.data.trim().startsWith("<!doctype")
    ) {
      throw new Error(
        "Server returned HTML instead of JSON - check API endpoint",
      );
    }

    return res.data;
  } catch (error) {
    console.error("Canvas creation API error:", error);
    console.error("Request URL:", `/canvas/create?user_id=${uid}`);
    console.error("Request data:", { media_id: mid, project_id: pid });
    throw error;
  }
}

// Note: For user info, prefer totalGetApi.user.getUser(userId)
// Kept for backward compatibility; consider migrating callers to totalGetApi
export async function getUserInfo(userId) {
  const uid = Number(userId);
  if (!Number.isFinite(uid))
    throw new Error("getUserInfo requires valid user id");
  const { data } = await totalGetApi.user.getUser(uid);
  return data;
}

export async function updateUserInfo(userId, updateData) {
  const uid = Number(userId);
  if (!Number.isFinite(uid))
    throw new Error("updateUserInfo requires valid user id");
  const res = await api.put(`/query/users/${uid}`, updateData);
  return res.data;
}

// Note: For friends, prefer totalGetApi.user.getUserWithFriends(userId)
// Kept for backward compatibility; consider migrating callers to totalGetApi
export async function getFriends(userId) {
  const uid = Number(userId);
  if (!Number.isFinite(uid))
    throw new Error("getFriends requires valid user id");
  const { data } = await totalGetApi.user.getUserWithFriends(uid);
  return data;
}

export async function leaveProject(userId, projectId) {
  const uid = Number(userId);
  const pid = Number(projectId);
  if (!Number.isFinite(uid) || !Number.isFinite(pid))
    throw new Error("leaveProject requires valid user id and project id");

  // 여러 엔드포인트 패턴 시도
  const endpoints = [
    { method: "delete", url: `/chat/projects/${pid}/members/${uid}` },
    {
      method: "post",
      url: `/chat/projects/${pid}/leave`,
      params: { user_id: uid },
    },
    {
      method: "delete",
      url: `/chat/projects/${pid}/members`,
      params: { user_id: uid },
    },
    {
      method: "post",
      url: `/chat/group-chat/${pid}/leave`,
      params: { user_id: uid },
    },
  ];

  let lastError = null;
  for (const endpoint of endpoints) {
    try {
      console.log(`Trying ${endpoint.method.toUpperCase()} ${endpoint.url}`);
      let response;
      if (endpoint.method === "delete") {
        response = await api.delete(
          endpoint.url,
          endpoint.params ? { params: endpoint.params } : {},
        );
      } else {
        response = await api.post(
          endpoint.url,
          null,
          endpoint.params ? { params: endpoint.params } : {},
        );
      }
      console.log("방 나가기 성공:", response.data);
      return response.data;
    } catch (error) {
      console.log(
        `Failed ${endpoint.method.toUpperCase()} ${endpoint.url}:`,
        error.response?.status,
      );
      lastError = error;
    }
  }

  // 모든 엔드포인트 실패
  throw lastError || new Error("방 나가기 실패: 모든 엔드포인트 시도 실패");
}
