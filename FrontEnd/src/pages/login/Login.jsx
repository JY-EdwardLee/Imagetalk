import GoogleLoginButton from './GoogleLoginButton.jsx';
import KakaoLoginButton from './KakaoLoginButton.jsx';
import NaverLoginButton from './NaverLoginButton.jsx';
import { useAuthStore } from '../../store/auth.js';

export default function Login() {
   const setLoading = useAuthStore(s => s.setLoading);
   const setRedirectPath = useAuthStore(s => s.setRedirectPath);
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
      setRedirectPath('/chatlist');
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
      setRedirectPath('/chatlist');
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
      setRedirectPath('/chatlist');
      setLoading(true);
      const params = new URLSearchParams({
         response_type: 'code',
         client_id: clientId,
         redirect_uri: redirectUri,
         state: state,
      });
      window.location.href = `https://nid.naver.com/oauth2.0/authorize?${params.toString()}`;
   };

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
            </div>
         </div>
      </>
   );
}
