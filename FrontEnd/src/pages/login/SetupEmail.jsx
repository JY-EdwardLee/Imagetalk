import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../store/auth.js';

const DOMAIN_OPTIONS = [
   '@naver.com',
   '@gmail.com',
   '@daum.net',
   '@hanmail.net',
   '@yahoo.com',
   '@outlook.com',
   '@nate.com',
   '@kakao.com',
];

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
   const [showDomainList, setShowDomainList] = useState(false);
   const [domainItems, setDomainItems] = useState(DOMAIN_OPTIONS);
   const [domainActive, setDomainActive] = useState(-1);

   useEffect(() => {
      // location.state에서 전달받은 이메일 또는 user 객체의 이메일 사용
      const initialEmail = location.state?.email || user?.email || '';
      setEmail(initialEmail);
   }, [location.state, user]);

   const validateEmail = email => {
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      return emailRegex.test(email);
   };

   const handleSubmit = async e => {
      e.preventDefault();
      setError('');

      if (!email.trim()) {
         setError('이메일을 입력해주세요.');
         return;
      }

      if (!validateEmail(email)) {
         setError('이메일을 확인해주세요');
         return;
      }

      setIsSubmitting(true);

      try {
         const apiBaseUrl = import.meta.env.VITE_API_BASE_URL;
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
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-slate-50 to-blue-50 px-4">
         <div className="w-full max-w-md rounded-3xl p-8 shadow-xl bg-white border border-slate-200">
            <div className="text-center mb-8">
               <h1 className="text-2xl font-bold text-slate-900">이미지톡에 오신 걸 환영합니다</h1>
               <p className="mt-2 text-sm text-slate-600">대표 이메일을 설정해주세요</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-6">
               <div className="space-y-2">
                  <label htmlFor="email" className="block text-sm font-semibold text-gray-800">
                     이메일 주소
                  </label>
                  <div className="relative">
                     <input
                        type="email"
                        id="email"
                        value={email}
                        onChange={e => {
                           const v = e.target.value;
                           setEmail(v);
                           if (error) setError('');
                           const at = v.indexOf('@');
                           const local = at >= 0 ? v.slice(0, at) : v;
                           const typed = at >= 0 ? v.slice(at) : '';
                           if (local && !v.endsWith(' ')) {
                              const items = DOMAIN_OPTIONS.filter(d =>
                                 typed ? d.startsWith(typed.toLowerCase()) : true,
                              );
                              setDomainItems(items);
                              setShowDomainList(items.length > 0);
                              setDomainActive(-1);
                           } else {
                              setShowDomainList(false);
                              setDomainActive(-1);
                           }
                        }}
                        onKeyDown={e => {
                           if (e.key === 'Enter') {
                              if (showDomainList && domainItems.length > 0) {
                                 const at = email.indexOf('@');
                                 const local = at >= 0 ? email.slice(0, at) : email;
                                 if (domainActive >= 0 && local) {
                                    e.preventDefault();
                                    const domain = domainItems[domainActive];
                                    setEmail(local + domain);
                                    setShowDomainList(false);
                                    return;
                                 }
                                 if (!email.includes('@') && local) {
                                    e.preventDefault();
                                    setEmail(local + domainItems[0]);
                                    setShowDomainList(false);
                                    return;
                                 }
                              }
                              return;
                           }
                           if (!showDomainList || domainItems.length === 0) return;
                           if (e.key === 'ArrowDown') {
                              e.preventDefault();
                              setDomainActive(prev => {
                                 const next = prev + 1;
                                 return next >= domainItems.length ? 0 : next;
                              });
                           } else if (e.key === 'ArrowUp') {
                              e.preventDefault();
                              setDomainActive(prev => {
                                 const next = prev - 1;
                                 return next < 0 ? domainItems.length - 1 : next;
                              });
                           } else if (e.key === 'Escape') {
                              setShowDomainList(false);
                           }
                        }}
                        onBlur={() => {
                           setTimeout(() => setShowDomainList(false), 100);
                        }}
                        onFocus={() => {
                           const v = email;
                           const at = v.indexOf('@');
                           const local = at >= 0 ? v.slice(0, at) : v;
                           const typed = at >= 0 ? v.slice(at) : '';
                           if (local) {
                              const items = DOMAIN_OPTIONS.filter(d =>
                                 typed ? d.startsWith(typed.toLowerCase()) : true,
                              );
                              setDomainItems(items);
                              setShowDomainList(items.length > 0);
                           }
                        }}
                        placeholder="example@email.com"
                        className="w-full px-4 py-3 border border-gray-200 rounded-xl bg-slate-50 text-sm text-gray-900 placeholder-gray-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        disabled={isSubmitting}
                     />
                     {showDomainList && domainItems.length > 0 && (
                        <ul className="absolute left-0 right-0 mt-1 bg-white border border-gray-200 rounded-xl shadow-lg z-20 max-h-48 overflow-y-auto text-xs">
                           {domainItems.map((d, idx) => {
                              const at = email.indexOf('@');
                              const local = at >= 0 ? email.slice(0, at) : email;
                              return (
                                 <li
                                    key={d}
                                    onMouseDown={e => e.preventDefault()}
                                    onClick={() => {
                                       if (!local) return;
                                       setEmail(local + d);
                                       setShowDomainList(false);
                                    }}
                                    className={`flex items-center justify-between px-3 py-2 cursor-pointer ${
                                       idx === domainActive ? 'bg-gray-100' : 'hover:bg-gray-50'
                                    }`}>
                                    <span>{local}</span>
                                    <span className="text-gray-400">{d}</span>
                                 </li>
                              );
                           })}
                        </ul>
                     )}
                  </div>
               </div>

               {error && <div className="text-xs text-red-500">{error}</div>}

               <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full py-3 bg-[#4E7AFE] text-white rounded-lg font-semibold hover:bg-[#4E7AFE] disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors">
                  {isSubmitting ? '설정 중...' : '이메일 설정'}
               </button>

               <button
                  type="button"
                  onClick={handleSkip}
                  disabled={isSubmitting}
                  className="w-full py-3 bg-gray-200 text-gray-700 rounded-lg font-semibold hover:bg-gray-300 disabled:bg-gray-100 disabled:cursor-not-allowed transition-colors">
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
