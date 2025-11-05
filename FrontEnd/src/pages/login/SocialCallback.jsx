import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuthStore } from '../../store/auth.js';
import { tokenManager, getAuthHeaders } from '../../apis/Baseapi.js';
import { useUserStore } from '../../store/userStore.js';
import { initSocket } from '../../socket/client.js';

export default function SocialCallback() {
   const navigate = useNavigate();
   const { provider } = useParams(); // 'google', 'kakao', 'naver'
   const [status, setStatus] = useState('');
   const [errorMessage, setErrorMessage] = useState('');
   const setLoading = useAuthStore(s => s.setLoading);
   const setAuthenticated = useAuthStore(s => s.setAuthenticated);
   const setUser = useAuthStore(s => s.setUser);
   const redirectPath = useAuthStore(s => s.redirectPath);
   const setMeFull = useUserStore(s => s.setMeFull);

   useEffect(() => {
      const processSocialCallback = async () => {
         const params = new URLSearchParams(window.location.search);
         const code = params.get('code');
         const returnedState = params.get('state');
         const storedState = sessionStorage.getItem(`oauth_state_${provider}`);

         // Provider 검증
         if (!['google', 'kakao', 'naver'].includes(provider)) {
            setLoading(false);
            setStatus('invalid_provider');
            return;
         }

         // Code 검증
         if (!code) {
            setLoading(false);
            setStatus('no_code');
            return;
         }

         // State 검증 (CSRF 방어) - 카카오는 state를 사용하지 않을 수 있음
         if (provider !== 'kakao' && (!returnedState || !storedState || returnedState !== storedState)) {
            setLoading(false);
            setStatus('state_mismatch');
            return;
         }

         // 백엔드로 code 전송하여 JWT 및 사용자 정보 받기
         try {
            const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr';
            
            // 네이버는 state도 함께 전송
            const requestBody = provider === 'naver' 
               ? { code, state: returnedState }
               : { code };
            
            const response = await fetch(`${apiBaseUrl}/auth/${provider}/token`, {
               method: 'POST',
               credentials: 'include',
               headers: {
                  'Content-Type': 'application/json',
               },
               body: JSON.stringify(requestBody),
            });

            if (!response.ok) {
               const errorData = await response.json();
               throw new Error(errorData.detail || `${provider} 로그인 실패`);
            }

            const data = await response.json();

            // 토큰 저장 (존재 시)
            const access = data.access_token || data.accessToken;
            const refresh = data.refresh_token || data.refreshToken;
            if (access) tokenManager.setAccessToken(access);
            if (refresh) tokenManager.setRefreshToken(refresh);

            // 항상 최신 사용자 정보 수화 (브라우저 캐시 회피)
            let meJson = null;
            try {
              const meRes = await fetch(`${apiBaseUrl}/auth/me`, {
                method: 'GET',
                credentials: 'include',
                headers: {
                  'Content-Type': 'application/json',
                  'Cache-Control': 'no-cache',
                  Pragma: 'no-cache',
                  ...getAuthHeaders(),
                },
                cache: 'no-store',
              });
              if (meRes.ok) {
                meJson = await meRes.json();
              }
            } catch {
              // 사용자 정보 조회 실패 시 무시
            }

            const finalUser = meJson || data.user || null;
            if (finalUser) {
              setUser(finalUser);
              setMeFull(finalUser);
              // Open global socket once after login
              try {
                const uid = Number(finalUser.user_id ?? finalUser.id);
                const name = finalUser.nickname || finalUser.name || '나';
                initSocket({ user_id: uid, name });
              } catch {
                // 소켓 초기화 실패 시 무시
              }
            }

            setAuthenticated(true);
            setLoading(false);

            // 신규 회원이면 이메일 설정 페이지로 이동
            if (data.is_new_user) {
               setStatus('new_user');
            } else {
               setStatus('ok');
            }

            // State 정리
            sessionStorage.removeItem(`oauth_state_${provider}`);
         } catch (error) {
            console.error(`${provider} 로그인 오류:`, error);
            setErrorMessage(error.message || '로그인 처리 중 오류가 발생했습니다.');
            setLoading(false);
            setStatus('error');
         }
      };

      processSocialCallback();
   }, [provider, setAuthenticated, setLoading, setUser, setMeFull]);

   useEffect(() => {
      if (status === 'state_mismatch' || status === 'no_code' || status === 'error' || status === 'invalid_provider') {
         const t = setTimeout(() => navigate('/login', { replace: true }), 2000);
         return () => clearTimeout(t);
      }
      if (status === 'new_user') {
         const t = setTimeout(
            () =>
               navigate('/setup-email', {
                  replace: true,
                  state: { email: useAuthStore.getState().user?.email || '' },
               }),
            800,
         );
         return () => clearTimeout(t);
      }
      if (status === 'ok') {
         const t = setTimeout(() => navigate(redirectPath || '/', { replace: true }), 800);
         return () => clearTimeout(t);
      }
   }, [status, navigate, redirectPath]);

   // Provider 이름 표시
   const getProviderName = () => {
      const names = {
         google: 'Google',
         kakao: '카카오',
         naver: '네이버',
      };
      return names[provider] || provider;
   };

   if (status === 'new_user') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">회원가입 완료! 🎉</div>
               <div className="mt-2 text-sm text-gray-600">이메일 설정 페이지로 이동 중...</div>
            </div>
         </div>
      );
   }

   if (status === 'ok') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">{getProviderName()} 인증 완료</div>
               <div className="mt-2 text-sm text-gray-600">다음 단계로 진행 중...</div>
            </div>
         </div>
      );
   }

   if (status === 'state_mismatch') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">인증 오류</div>
               <div className="mt-2 text-sm text-red-500">상태 값이 일치하지 않습니다.</div>
            </div>
         </div>
      );
   }

   if (status === 'no_code') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">인증 오류</div>
               <div className="mt-2 text-sm text-red-500">코드가 없습니다.</div>
            </div>
         </div>
      );
   }

   if (status === 'invalid_provider') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">인증 오류</div>
               <div className="mt-2 text-sm text-red-500">지원하지 않는 소셜 로그인입니다.</div>
            </div>
         </div>
      );
   }

   if (status === 'error') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">로그인 실패</div>
               <div className="mt-2 text-sm text-red-500">{errorMessage}</div>
               <div className="mt-4 text-xs text-gray-500">잠시 후 로그인 페이지로 이동합니다...</div>
            </div>
         </div>
      );
   }

   return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
         <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
            <div className="text-lg font-semibold">처리 중...</div>
            <div className="mt-2 text-sm text-gray-600">{getProviderName()} 로그인 진행 중입니다...</div>
         </div>
      </div>
   );
}
