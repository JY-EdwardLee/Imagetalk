import GoogleLoginButton from './GoogleLoginButton.jsx';
import KakaoLoginButton from './KakaoLoginButton.jsx';
import NaverLoginButton from './NaverLoginButton.jsx';
import { useAuthStore } from '../../store/auth.js';
import { useUserStore } from '../../store/userStore.js';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { emailLogin } from '../../apis/authApi.js';
import { initSocket } from '../../socket/client.js';

export default function Login() {
   const setLoading = useAuthStore(s => s.setLoading);
   const setRedirectPath = useAuthStore(s => s.setRedirectPath);
   const setAuthenticated = useAuthStore(s => s.setAuthenticated);
   const setUser = useAuthStore(s => s.setUser);
   const setMeFull = useUserStore(s => s.setMeFull);
   const navigate = useNavigate();
   const [email, setEmail] = useState('');
   const [err, setErr] = useState('');
   const handleGoogle = () => {
      const clientId = import.meta.env.VITE_GOOGLE_AUTH_CLIENT_ID;
      const redirectUri = import.meta.env.VITE_GOOGLE_REDIRECT_URI || `${window.location.origin}/google/redirect`;
      const scope =
         import.meta.env.VITE_GOOGLE_SCOPE ||
         'https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile';
      const stateArray = new Uint8Array(16);
      crypto.getRandomValues(stateArray);
      const state = Array.from(stateArray)
         .map(b => b.toString(16).padStart(2, '0'))
         .join('');

      sessionStorage.setItem('oauth_state_google', state);
      setRedirectPath('/');
      setLoading(true);

      const params = new URLSearchParams({
         client_id: clientId,
         redirect_uri: redirectUri,
         response_type: 'code',
         scope,
         access_type: 'offline',
         include_granted_scopes: 'true',
         state,
         prompt: 'consent',
      });
      window.location.href = `https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`;
   };
   const handleKakao = () => {
      const clientId = import.meta.env.VITE_KAKAO_REST_API_KEY;
      const redirectUri = import.meta.env.VITE_KAKAO_REDIRECT_URI || `${window.location.origin}/kakao/redirect`;
      const stateArray = new Uint8Array(16);
      crypto.getRandomValues(stateArray);
      const state = Array.from(stateArray)
         .map(b => b.toString(16).padStart(2, '0'))
         .join('');
      sessionStorage.setItem('oauth_state_kakao', state);
      setRedirectPath('/');
      setLoading(true);
      const params = new URLSearchParams({
         client_id: clientId,
         redirect_uri: redirectUri,
         response_type: 'code',
      });
      window.location.href = `https://kauth.kakao.com/oauth/authorize?${params.toString()}`;
   };
   const handleNaver = () => {
      const clientId = import.meta.env.VITE_NAVER_CLIENT_ID;
      const redirectUri = import.meta.env.VITE_NAVER_REDIRECT_URI || `${window.location.origin}/naver/redirect`;
      const stateArray = new Uint8Array(16);
      crypto.getRandomValues(stateArray);
      const state = Array.from(stateArray)
         .map(b => b.toString(16).padStart(2, '0'))
         .join('');
      sessionStorage.setItem('oauth_state_naver', state);
      setRedirectPath('/');
      setLoading(true);
      const params = new URLSearchParams({
         response_type: 'code',
         client_id: clientId,
         redirect_uri: redirectUri,
         state: state,
      });
      window.location.href = `https://nid.naver.com/oauth2.0/authorize?${params.toString()}`;
   };
   //  const handleTempLogin = async () => {
   //     setErr('');
   //     if (!email || !email.includes('@')) {
   //        setErr('이메일을 올바르게 입력하세요.');
   //        return;
   //     }
   //     try {
   //        setLoading(true);
   //        const data = await emailLogin(email);
   //        const user = data?.user || null;
   //        if (user) {
   //           setUser(user);
   //           try {
   //              setMeFull(user);
   //           } catch {
   //              void 0;
   //           }
   //           try {
   //              const uid = Number(user.user_id ?? user.id);
   //              const name = user.nickname || user.name || '나';
   //              initSocket({ user_id: uid, name });
   //           } catch {
   //              void 0;
   //           }
   //        }
   //        setAuthenticated(true);
   //        navigate('/', { replace: true });
   //     } catch (e) {
   //        setErr(e?.response?.data?.detail || '임시 로그인에 실패했습니다.');
   //     } finally {
   //        setLoading(false);
   //     }
   //  };

   return (
      <>
         <div className="min-h-screen flex items-center justify-center bg-gray-100">
            <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white">
               <div className="text-center">
                  <h1 className="text-2xl font-bold">로그인</h1>
                  <p className="mt-2 text-gray-600 text-sm">소셜 계정으로 간편하게 시작하세요</p>
               </div>
               <div className="mt-6 space-y-3">
                  <GoogleLoginButton onClick={handleGoogle} />
                  <KakaoLoginButton onClick={handleKakao} />
                  <NaverLoginButton onClick={handleNaver} />
               </div>
               {/* <div className="mt-8">
                  <div className="text-xs text-gray-400 mb-2">또는</div>
                  <div className="flex gap-2">
                     <input
                        className="flex-1 border rounded-md px-3 py-2 text-sm"
                        type="email"
                        placeholder="이메일 입력"
                        value={email}
                        onChange={e => setEmail(e.target.value)}
                     />
                     <button className="px-3 py-2 text-sm rounded-md bg-gray-800 text-white" onClick={handleTempLogin}>
                        임시 로그인
                     </button>
                  </div>
                  {err && <div className="mt-2 text-xs text-red-500">{err}</div>}
               </div> */}
            </div>
         </div>
      </>
   );
}
