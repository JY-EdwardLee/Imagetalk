import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr/api';

const PAPAGO_SECRET_KEY = import.meta.env.VITE_PAPAGO_SECRET_KEY || '';

const PAPAGO_CLIENT_ID = import.meta.env.VITE_PAPAGO_CLIENT_ID || '';

// Axios 인스턴스 생성 (chat-producer용)
const api = axios.create({
   baseURL: API_BASE_URL,
   headers: {
      'Content-Type': 'application/json',
   },
   withCredentials: true, // 쿠키 전송을 위해 필요
});

// Query Service용 Axios 인스턴스
const queryApi = axios.create({
   baseURL: `${API_BASE_URL}/query`,
   headers: {
      'Content-Type': 'application/json',
   },
   withCredentials: true,
});

// Papago API
const papagoApi = axios.create({
   baseURL: `https://papago.apigw.ntruss.com/nmt/v1/translation`,
   headers: {
      'Content-Type': 'application/json',
      'x-ncp-apigw-api-key-id': PAPAGO_CLIENT_ID,
      'x-ncp-apigw-api-key': PAPAGO_SECRET_KEY,
   },
});

// 토큰 관리 유틸리티 - 추후 https로 구현시 localstorage대신 cookie사용
export const tokenManager = {
   getAccessToken: () => localStorage.getItem('accessToken'),
   setAccessToken: token => localStorage.setItem('accessToken', token),
   getRefreshToken: () => localStorage.getItem('refreshToken'),
   setRefreshToken: token => localStorage.setItem('refreshToken', token),
   clearTokens: () => {
      localStorage.removeItem('accessToken');
      localStorage.removeItem('refreshToken');
   },
};

export const getAuthHeaders = () => {
   // 쿠키 기반 인증만 사용
   return {};
};

// 토큰 갱신 중복 방지를 위한 플래그
let isRefreshing = false;
let failedQueue = [];
let redirectInProgress = false;

const processQueue = (error, token = null) => {
   failedQueue.forEach(prom => {
      if (error) {
         prom.reject(error);
      } else {
         prom.resolve(token);
      }
   });
   failedQueue = [];
};

// 요청 인터셉터: 쿠키만 전송 (Authorization 헤더 주입 안 함)
api.interceptors.request.use(
   config => {
      return config;
   },
   error => {
      return Promise.reject(error);
   },
);

// 응답 인터셉터: 401 에러 시 토큰 갱신 시도
api.interceptors.response.use(
   response => {
      return response;
   },
   async error => {
      const originalRequest = error.config;

      // 401 에러이고 재시도하지 않은 요청인 경우
      if (error.response?.status === 401 && !originalRequest._retry) {
         if (isRefreshing) {
            // 이미 토큰 갱신 중이면 큐에 추가
            return new Promise((resolve, reject) => {
               failedQueue.push({ resolve, reject });
            })
               .then(() => {
                  return api(originalRequest);
               })
               .catch(err => {
                  return Promise.reject(err);
               });
         }

         originalRequest._retry = true;
         isRefreshing = true;

         try {
            // 쿠키 기반 토큰 갱신 요청 (응답으로 토큰을 저장하지 않음)
            await axios.post(`${API_BASE_URL}/auth/refresh`, {}, { withCredentials: true });

            // 대기 중인 요청들 처리
            processQueue(null, null);

            // 원래 요청 재시도 (쿠키 갱신이 되었으므로 그대로 재요청)
            return api(originalRequest);
         } catch (refreshError) {
            // 토큰 갱신 실패 시: 인증 라우트가 아닌 경우에만 /login으로 이동
            processQueue(refreshError, null);
            try {
               const path = window.location?.pathname || '';
               const isAuthRoute =
                  path === '/' ||
                  path === '/login' ||
                  path === '/setup-email' ||
                  /\/(google|kakao|naver)\/redirect$/.test(path);
               if (!isAuthRoute && !redirectInProgress) {
                  redirectInProgress = true;
                  window.location.href = '/login';
               }
            } catch {
               /* ignore */
            }
            return Promise.reject(refreshError);
         } finally {
            isRefreshing = false;
         }
      }

      return Promise.reject(error);
   },
);

// API 에러 핸들러
export const handleApiError = error => {
   if (error.response) {
      // 서버가 응답을 반환한 경우
      const { status, data } = error.response;

      switch (status) {
         case 400:
            return { message: data?.message || '잘못된 요청입니다.', status };
         case 401:
            return { message: '인증이 필요합니다.', status };
         case 403:
            return { message: '접근 권한이 없습니다.', status };
         case 404:
            return { message: '요청한 리소스를 찾을 수 없습니다.', status };
         case 500:
            return { message: '서버 오류가 발생했습니다.', status };
         default:
            return { message: data?.message || '오류가 발생했습니다.', status };
      }
   } else if (error.request) {
      // 요청은 보냈지만 응답을 받지 못한 경우
      return { message: '서버와 연결할 수 없습니다.', status: null };
   } else {
      // 요청 설정 중 오류가 발생한 경우
      return {
         message: error.message || '요청 중 오류가 발생했습니다.',
         status: null,
      };
   }
};

export default api;
export { queryApi, papagoApi, api };
