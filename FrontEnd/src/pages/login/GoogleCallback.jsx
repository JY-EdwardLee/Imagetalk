import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../../store/auth.js';

export default function GoogleCallback() {
   const navigate = useNavigate();
   const [status, setStatus] = useState('');
   const [errorMessage, setErrorMessage] = useState('');
   const setLoading = useAuthStore(s => s.setLoading);
   const setAuthenticated = useAuthStore(s => s.setAuthenticated);
   const setUser = useAuthStore(s => s.setUser);
   const redirectPath = useAuthStore(s => s.redirectPath);

   useEffect(() => {
      const processGoogleCallback = async () => {
         const params = new URLSearchParams(window.location.search);
         const code = params.get('code');
         const returnedState = params.get('state');
         const storedState = sessionStorage.getItem('oauth_state_google');

         // Code 검증
         if (!code) {
            setLoading(false);
            setStatus('no_code');
            return;
         }

         // State 검증 (CSRF 방어)
         if (!returnedState || !storedState || returnedState !== storedState) {
            setLoading(false);
            setStatus('state_mismatch');
            return;
         }

         // 백엔드로 code 전송하여 JWT 및 사용자 정보 받기
         try {
            const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
            const response = await fetch(`${apiBaseUrl}/auth/google/token`, {
               method: 'POST',
               credentials: 'include',
               headers: {
                  'Content-Type': 'application/json',
               },
               body: JSON.stringify({ code }),
            });

            if (!response.ok) {
               const errorData = await response.json();
               throw new Error(errorData.detail || 'Google 로그인 실패');
            }

            const data = await response.json();

            // 사용자 정보 및 인증 상태 저장
            setUser(data.user);
            setAuthenticated(true);
            setLoading(false);
            setStatus('ok');

            // State 정리
            sessionStorage.removeItem('oauth_state_google');
         } catch (error) {
            console.error('Google 로그인 오류:', error);
            setErrorMessage(error.message || '로그인 처리 중 오류가 발생했습니다.');
            setLoading(false);
            setStatus('error');
         }
      };

      processGoogleCallback();
   }, [setAuthenticated, setLoading, setUser]);

   useEffect(() => {
      if (status === 'state_mismatch' || status === 'no_code' || status === 'error') {
         const t = setTimeout(() => navigate('/login', { replace: true }), 2000);
         return () => clearTimeout(t);
      }
      if (status === 'ok') {
         const t = setTimeout(() => navigate(redirectPath || '/', { replace: true }), 800);
         return () => clearTimeout(t);
      }
   }, [status, navigate, redirectPath]);

<<<<<<< HEAD
      // 백엔드로 code 전송하여 JWT 및 사용자 정보 받기
      try {
        const apiBaseUrl =
          import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
        const response = await fetch(`${apiBaseUrl}/auth/google/token`, {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ code }),
        });

        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.detail || "Google 로그인 실패");
        }

        const data = await response.json();

        // 사용자 정보 및 인증 상태 저장
        setUser(data.user);
        setAuthenticated(true);
        setLoading(false);
        setStatus("ok");

        // State 정리
        sessionStorage.removeItem("oauth_state_google");
      } catch (error) {
        console.error("Google 로그인 오류:", error);
        setErrorMessage(error.message || "로그인 처리 중 오류가 발생했습니다.");
        setLoading(false);
        setStatus("error");
      }
    };

    processGoogleCallback();
  }, [setAuthenticated, setLoading, setUser]);

  useEffect(() => {
    if (
      status === "state_mismatch" ||
      status === "no_code" ||
      status === "error"
    ) {
      const t = setTimeout(() => navigate("/login", { replace: true }), 2000);
      return () => clearTimeout(t);
    }
    if (status === "ok") {
      const t = setTimeout(
        () => navigate(redirectPath || "/", { replace: true }),
        800,
      );
      return () => clearTimeout(t);
    }
  }, [status, navigate, redirectPath]);

  if (status === "ok") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">Google 인증 완료</div>
          <div className="mt-2 text-sm text-gray-600">
            다음 단계로 진행 중...
          </div>
        </div>
      </div>
    );
  }

  if (status === "state_mismatch") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">인증 오류</div>
          <div className="mt-2 text-sm text-red-500">
            상태 값이 일치하지 않습니다.
          </div>
        </div>
      </div>
    );
  }

  if (status === "no_code") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">인증 오류</div>
          <div className="mt-2 text-sm text-red-500">코드가 없습니다.</div>
        </div>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">로그인 실패</div>
          <div className="mt-2 text-sm text-red-500">{errorMessage}</div>
          <div className="mt-4 text-xs text-gray-500">
            잠시 후 로그인 페이지로 이동합니다...
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-100">
      <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
        <div className="text-lg font-semibold">처리 중...</div>
        <div className="mt-2 text-sm text-gray-600">
          Google 로그인 진행 중입니다...
        </div>
      </div>
    </div>
  );
=======
   if (status === 'ok') {
      return (
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
               <div className="text-lg font-semibold">Google 인증 완료</div>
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
            <div className="mt-2 text-sm text-gray-600">Google 로그인 진행 중입니다...</div>
         </div>
      </div>
   );
>>>>>>> 752c9aa3efc68ccd986306643ba4b94496a3cac8
}
