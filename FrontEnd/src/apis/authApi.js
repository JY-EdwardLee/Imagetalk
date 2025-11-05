/**
 * 인증/인가 관련 API 모듈
 */

import api from './Baseapi';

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
    const { data } = await api.post('/auth/logout');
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
    const { data } = await api.post('/auth/refresh');
    return data;
  } catch (error) {
    console.error('토큰 갱신 API 오류:', error);
    throw error;
  }
};

/**
 * 임시 로그인: 이메일만으로 로그인
 */
export const emailLogin = async (email) => {
  try {
    const { data } = await api.post('/auth/login', { email });
    return data;
  } catch (error) {
    console.error('임시 로그인 API 오류:', error);
    throw error;
  }
};

/**
 * 현재 사용자 정보 조회
 */
export const getCurrentUser = async () => {
  try {
    const { data } = await api.get('/auth/users/me');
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
    const { data } = await api.get(`/auth/users/${encodeURIComponent(userId)}`);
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
  const isDataUrl = typeof profile_image === 'string' && /^data:image\//.test(profile_image);

  const send = async (method, body, headers) => {
    if (method === 'PATCH') return api.patch('/auth/users/me', body, { headers });
    if (method === 'PUT') return api.put('/auth/users/me', body, { headers });
    return api.request({ url: '/auth/users/me', method, data: body, headers });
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

      let res = await send('PATCH', fd, {});
      if (res.status === 405) {
        // 서버가 PATCH 미지원 시 PUT 재시도
        res = await send('PUT', fd, {});
      }
      const data = res.data;
      return normalizeUser(data) || data;
    }

    // JSON 전송 (URL 문자열이거나 이미지 미변경)
    const payload = {};
    if (email != null) payload.email = email;
    if (nickname != null) payload.nickname = nickname;
    if (language != null) payload.language = language;
    if (profile_image != null) payload.profile_image = profile_image; // URL 전달 시

    let res = await send('PATCH', payload, { 'Content-Type': 'application/json' });
    if (res.status === 405) {
      res = await send('PUT', payload, { 'Content-Type': 'application/json' });
    }
    const data = res.data;
    return normalizeUser(data) || data;
  } catch (error) {
    console.error('내 프로필 수정 API 오류:', error);
    throw error;
  }
};
export const deleteCurrentUser = async () => {
  try {
    const { data } = await api.delete('/auth/users/me');
    return data;
  } catch (error) {
    console.error('회원 탈퇴 API 오류:', error);
    throw error;
  }
};
