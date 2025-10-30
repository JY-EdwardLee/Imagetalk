/**
 * 인증/인가 관련 API 모듈
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr';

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
         },
      });

      if (!response.ok) {
         throw new Error('사용자 정보 조회 실패');
      }

      const data = await response.json();
      return data;
   } catch (error) {
      console.error('사용자 정보 조회 API 오류:', error);
      throw error;
   }
};

/**
 * 사용자 정보 조회
 */
export const getUserById = async (userId) => {
   try {
      const response = await fetch(`${API_BASE_URL}/auth/users/${encodeURIComponent(userId)}`, {
         method: 'GET',
         credentials: 'include',
         headers: {
            'Content-Type': 'application/json',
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
      return data;
   } catch (error) {
      console.error('사용자 프로필 조회 API 오류:', error);
      throw error;
   }
};
