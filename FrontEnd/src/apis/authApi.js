/**
 * 인증/인가 관련 API 모듈
 *
 * 주의: GET 관련 API는 totalGetApi.js로 이전되었습니다.
 * 사용자 조회 관련 함수는 totalGetApi.js의 userApi를 사용하세요.
 */

import api from './Baseapi';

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
      if (error?.response?.status !== 401) {
         console.error('토큰 갱신 API 오류:', error);
      }
      throw error;
   }
};

/**
 * 임시 로그인: 이메일만으로 로그인
 */
export const emailLogin = async email => {
   try {
      const { data } = await api.post('/auth/login', { email });
      return data;
   } catch (error) {
      console.error('임시 로그인 API 오류:', error);
      throw error;
   }
};

/**
 * 내 프로필 수정: PATCH /auth/users/me
 * - JSON(application/json): { email?, nickname?, language?, profile_image?(URL) }
 * - Multipart(form-data): fields(email?, nickname?, language?) + file (이미지 Blob)
 *   profile_image가 data URL일 경우 파일 업로드 처리
 */
export const updateCurrentUser = async ({ email, nickname, language, profile_image, profileImageFile } = {}) => {
   try {
      const appendFields = formData => {
         if (email !== undefined) formData.append('email', email);
         if (nickname !== undefined) formData.append('nickname', nickname);
         if (language !== undefined) formData.append('language', language);
      };

      const sendMultipart = async fileBlob => {
         const formData = new FormData();
         appendFields(formData);
         const filename = (profileImageFile && profileImageFile.name) || fileBlob.name || 'avatar';
         formData.append('file', fileBlob, filename);
         const { data } = await api.patch('/auth/users/me', formData, {
            headers: {
               'Content-Type': 'multipart/form-data',
            },
         });
         return data;
      };

      if (profileImageFile instanceof File || profileImageFile instanceof Blob) {
         return await sendMultipart(profileImageFile);
      }

      const isDataUrl = typeof profile_image === 'string' && /^data:image\//i.test(profile_image);
      if (isDataUrl) {
         const response = await fetch(profile_image);
         const blob = await response.blob();
         const mime = blob.type || 'image/png';
         const ext = mime.split('/')[1] || 'png';
         const file = new File([blob], `avatar.${ext}`, { type: mime });
         return await sendMultipart(file);
      }

      const payload = {};
      if (email !== undefined) payload.email = email;
      if (nickname !== undefined) payload.nickname = nickname;
      if (language !== undefined) payload.language = language;
      if (profile_image !== undefined) payload.profile_image = profile_image;

      const { data } = await api.patch('/auth/users/me', payload);
      return data;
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

// 마이그레이션 가이드:
// - getCurrentUser() -> totalGetApi.user.getCurrentUser()
// - getUserById(id) -> totalGetApi.user.getUserById(id)
