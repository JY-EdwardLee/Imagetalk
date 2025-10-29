import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../store/auth.js';

export default function SetupEmail() {
   const navigate = useNavigate();
   const location = useLocation();
   const user = useAuthStore(s => s.user);
   const setUser = useAuthStore(s => s.setUser);
   const redirectPath = useAuthStore(s => s.redirectPath);
   
   // 소셜 인증에서 받아온 이메일이 있으면 사용, 없으면 빈 문자열
   const [email, setEmail] = useState('');
   const [isSubmitting, setIsSubmitting] = useState(false);
   const [error, setError] = useState('');

   useEffect(() => {
      // location.state에서 전달받은 이메일 또는 user 객체의 이메일 사용
      const initialEmail = location.state?.email || user?.email || '';
      setEmail(initialEmail);
   }, [location.state, user]);

   const validateEmail = (email) => {
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      return emailRegex.test(email);
   };

   const handleSubmit = async (e) => {
      e.preventDefault();
      setError('');

      if (!email.trim()) {
         setError('이메일을 입력해주세요.');
         return;
      }

      if (!validateEmail(email)) {
         setError('올바른 이메일 형식이 아닙니다.');
         return;
      }

      setIsSubmitting(true);

      try {
         const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr';
         const response = await fetch(`${apiBaseUrl}/auth/setup-email`, {
            method: 'PATCH',
            credentials: 'include',
            headers: {
               'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email }),
         });

         if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || '이메일 설정에 실패했습니다.');
         }

         const data = await response.json();
         
         // 사용자 정보 업데이트
         setUser({ ...user, email: data.email });

         // 메인 페이지로 이동
         navigate(redirectPath || '/', { replace: true });
      } catch (error) {
         console.error('이메일 설정 오류:', error);
         setError(error.message || '이메일 설정 중 오류가 발생했습니다.');
      } finally {
         setIsSubmitting(false);
      }
   };

   const handleSkip = () => {
      // 이메일 설정을 건너뛰고 메인 페이지로 이동
      navigate(redirectPath || '/', { replace: true });
   };

   return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
         <div className="w-full max-w-md rounded-2xl p-8 shadow-md bg-white">
            <div className="text-center mb-6">
               <h1 className="text-2xl font-bold">환영합니다! 🎉</h1>
               <p className="mt-2 text-gray-600 text-sm">
                  대표 이메일을 설정해주세요
               </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
               <div>
                  <label htmlFor="email" className="block text-sm font-medium text-gray-700 mb-2">
                     이메일 주소
                  </label>
                  <input
                     type="email"
                     id="email"
                     value={email}
                     onChange={(e) => setEmail(e.target.value)}
                     placeholder="example@email.com"
                     className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                     disabled={isSubmitting}
                  />
               </div>

               {error && (
                  <div className="text-sm text-red-500 text-center">
                     {error}
                  </div>
               )}

               <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
               >
                  {isSubmitting ? '설정 중...' : '이메일 설정'}
               </button>

               <button
                  type="button"
                  onClick={handleSkip}
                  disabled={isSubmitting}
                  className="w-full py-3 bg-gray-200 text-gray-700 rounded-lg font-semibold hover:bg-gray-300 disabled:bg-gray-100 disabled:cursor-not-allowed transition-colors"
               >
                  나중에 설정하기
               </button>
            </form>

            <div className="mt-6 text-center text-xs text-gray-500">
               <p>이메일은 알림 및 중요한 정보를 받는 데 사용됩니다.</p>
               <p className="mt-1">나중에 설정에서 변경할 수 있습니다.</p>
            </div>
         </div>
      </div>
   );
}
