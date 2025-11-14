/**
 * 친구 관련 API 모듈
 */

import { getAuthHeaders } from "./Baseapi";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "https://dev.ssafy-playcon.co.kr/api";

const parseError = async (response, fallbackMsg) => {
  try {
    const err = await response.json();
    const detail = Array.isArray(err?.detail)
      ? err.detail
          .map((d) => d?.msg)
          .filter(Boolean)
          .join(", ")
      : typeof err?.detail === "string"
        ? err.detail
        : err?.message;
    throw new Error(detail || fallbackMsg);
  } catch {
    throw new Error(fallbackMsg);
  }
};

export const searchUserByEmail = async (email) => {
  const res = await fetch(`${API_BASE_URL}/auth/friends/search`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ email }),
  });
  if (!res.ok) await parseError(res, "사용자 검색 실패");
  return res.json();
};

export const requestFriend = async (receiver_email) => {
  const res = await fetch(`${API_BASE_URL}/auth/friends/request`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ receiver_email }),
  });
  if (!res.ok) await parseError(res, "존재하지 않는 이메일입니다");
  return res.json();
};

export const getFriendRequests = async () => {
  const res = await fetch(`${API_BASE_URL}/auth/friends/requests`, {
    method: "GET",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
  });
  if (!res.ok) await parseError(res, "친구 요청 목록 조회 실패");
  return res.json();
};

export const acceptFriend = async (friend_id) => {
  const res = await fetch(`${API_BASE_URL}/auth/friends/accept`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ friend_id }),
  });
  if (!res.ok) await parseError(res, "친구 요청 수락 실패");
  return res.json();
};

export const rejectFriend = async (friend_id) => {
  const res = await fetch(`${API_BASE_URL}/auth/friends/reject`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ friend_id }),
  });
  if (!res.ok) await parseError(res, "친구 요청 거절 실패");
  return res.json();
};

export const getFriendList = async (user_id) => {
  const res = await fetch(
    `${API_BASE_URL}/query/users/${encodeURIComponent(user_id)}/friends`,
    {
      method: "GET",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    },
  );
  if (!res.ok) await parseError(res, "친구 목록 조회 실패");
  return res.json();
};

export const deleteFriend = async (friend_id) => {
  const res = await fetch(
    `${API_BASE_URL}/auth/friends/${encodeURIComponent(friend_id)}`,
    {
      method: "DELETE",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    },
  );
  if (!res.ok) await parseError(res, "친구 삭제 실패");
  return res.json();
};

export const getReceivedFriendRequests = async (user_id) => {
  const res = await fetch(
    `${API_BASE_URL}/query/users/${encodeURIComponent(user_id)}/friend-requests/received`,
    {
      method: "GET",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    },
  );
  if (!res.ok) await parseError(res, "받은 친구 요청 목록 조회 실패");
  return res.json();
};

export const getRequestedFriendRequests = async (user_id) => {
  const res = await fetch(
    `${API_BASE_URL}/query/users/${encodeURIComponent(user_id)}/friend-requests/requested`,
    {
      method: "GET",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    },
  );
  if (!res.ok) await parseError(res, "보낸 친구 요청 목록 조회 실패");
  return res.json();
};

export const cancelFriendRequest = async (friend_id) => {
  const res = await fetch(`${API_BASE_URL}/auth/friends/cancel`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ friend_id }),
  });
  if (!res.ok) await parseError(res, "친구 요청 취소 실패");
  return res.json();
};
