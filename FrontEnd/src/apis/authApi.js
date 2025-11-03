/**
 * 인증/인가 관련 API 모듈
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr';
import { getAuthHeaders } from './Baseapi';

// 서버 응답을 프론트 표준 형태로 정규화
const normalizeUser = (u) => {
  if (!u) return null;
  const info = u.user_info || {};
  return {
    user_id: u.user_id ?? u.id ?? info.user_id ?? info.id,
    email: u.email ?? info.email ?? '',
    name: u.name ?? info.name ?? '',
    nickname: u.nickname ?? info.nickname ?? (u.name ?? info.name ?? ''),
    language: u.language ?? info.language ?? 'ko',
    profile_image: u.profile_image ?? u.avatarUrl ?? info.profile_image ?? info.avatarUrl ?? '',
    social_provider: u.social_provider ?? u.provider ?? info.social_provider ?? info.provider ?? '',
    created_at: u.created_at ?? info.created_at,
    updated_at: u.updated_at ?? info.updated_at,
  };
};

/**
 * 로그아웃 API 호출
 * - 서버에서 Refresh Token을 DB에서 삭제
 * - HttpOnly Cookie 삭제
 */
export const logout = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/logout`, {
      method: 'POST',
      credentials: 'include', // 쿠키 포함
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || '로그아웃 실패');
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('로그아웃 API 오류:', error);
    throw error;
  }
};

/**
 * 토큰 갱신 API 호출
 */
export const refreshToken = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
    });

    if (!response.ok) {
      throw new Error('토큰 갱신 실패');
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('토큰 갱신 API 오류:', error);
    throw error;
  }
};

/**
 * 현재 사용자 정보 조회
 */
export const getCurrentUser = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/me`, {
      method: 'GET',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
    });

    if (!response.ok) {
      throw new Error('사용자 정보 조회 실패');
    }

    const data = await response.json();
    return normalizeUser(data) || data;
  } catch (error) {
    console.error('사용자 정보 조회 API 오류:', error);
    throw error;
  }
};

/**
 * 사용자 정보 조회 (친구 등)
 */
export const getUserById = async (userId) => {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/users/${encodeURIComponent(userId)}`, {
      method: 'GET',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
    });

    if (!response.ok) {
      try {
        const errorData = await response.json();
        const detail = Array.isArray(errorData?.detail)
          ? errorData.detail.map((d) => d?.msg).filter(Boolean).join(', ')
          : errorData?.detail;
        throw new Error(detail || '사용자 정보 조회 실패');
      } catch (_) {
        throw new Error('사용자 정보 조회 실패');
      }
    }

    const data = await response.json();
    return normalizeUser(data) || data;
  } catch (error) {
    console.error('사용자 프로필 조회 API 오류:', error);
    throw error;
  }
};

/**
 * 내 프로필 수정: PATCH /auth/users/me
 * - JSON(application/json): { email?, nickname?, language?, profile_image?(URL) }
 * - Multipart(form-data): fields(email?, nickname?, language?) + file (이미지 Blob)
 *   profile_image가 data URL일 경우 파일 업로드 처리
 */
export const updateCurrentUser = async ({ email, nickname, language, profile_image } = {}) => {
  const url = `${API_BASE_URL}/auth/users/me`;

  const isDataUrl = typeof profile_image === 'string' && /^data:image\//.test(profile_image);

  const send = async (method, body, headers) => {
    const res = await fetch(url, {
      method,
      credentials: 'include',
      headers,
      body,
    });
    return res;
  };

  try {
    if (isDataUrl) {
      // data URL -> Blob 변환 후 multipart 전송
      const blob = await (await fetch(profile_image)).blob();
      const mime = blob.type || 'image/png';
      const ext = mime.split('/')[1] || 'png';
      const fd = new FormData();
      if (email != null) fd.append('email', email);
      if (nickname != null) fd.append('nickname', nickname);
      if (language != null) fd.append('language', language);
      fd.append('file', blob, `avatar.${ext}`);

      let res = await send('PATCH', fd, { ...getAuthHeaders() });
      if (res.status === 405) {
        // 서버가 PATCH 미지원 시 PUT 재시도
        res = await send('PUT', fd, { ...getAuthHeaders() });
      }
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        const detail = Array.isArray(err?.detail)
          ? err.detail.map((d) => d?.msg).filter(Boolean).join(', ')
          : (err?.detail || err?.message);
        throw new Error(detail || '프로필 업데이트 실패');
      }
      const data = await res.json();
      return normalizeUser(data) || data;
    }

    // JSON 전송 (URL 문자열이거나 이미지 미변경)
    const payload = {};
    if (email != null) payload.email = email;
    if (nickname != null) payload.nickname = nickname;
    if (language != null) payload.language = language;
    if (profile_image != null) payload.profile_image = profile_image; // URL 전달 시

    let res = await send(
      'PATCH',
      JSON.stringify(payload),
      { 'Content-Type': 'application/json', ...getAuthHeaders() },
    );
    if (res.status === 405) {
      res = await send('PUT', JSON.stringify(payload), { 'Content-Type': 'application/json', ...getAuthHeaders() });
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      const detail = Array.isArray(err?.detail)
        ? err.detail.map((d) => d?.msg).filter(Boolean).join(', ')
        : (err?.detail || err?.message);
      throw new Error(detail || '프로필 업데이트 실패');
    }
    const data = await res.json();
    return normalizeUser(data) || data;
  } catch (error) {
    console.error('내 프로필 수정 API 오류:', error);
    throw error;
  }
};
export const deleteCurrentUser = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/users/me`, {
      method: 'DELETE',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      const detail = Array.isArray(err?.detail)
        ? err.detail.map((d) => d?.msg).filter(Boolean).join(', ')
        : (err?.detail || err?.message);
      throw new Error(detail || '회원 탈퇴 실패');
    }

    // 서버가 메시지 또는 유저 객체를 반환할 수 있음
    const data = await response.json().catch(() => ({}));
    return data;
  } catch (error) {
    console.error('회원 탈퇴 API 오류:', error);
    throw error;
  }
};
