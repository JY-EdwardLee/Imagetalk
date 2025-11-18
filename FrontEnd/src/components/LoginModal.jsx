import React from 'react';
import GoogleLoginButton from '../pages/login/GoogleLoginButton.jsx';
import KakaoLoginButton from '../pages/login/KakaoLoginButton.jsx';
import NaverLoginButton from '../pages/login/NaverLoginButton.jsx';
import { useAuthStore } from '../store/auth.js';
import { emailLogin } from '../apis/authApi.js';

export default function LoginModal({ open, onClose }) {
   const setLoading = useAuthStore(s => s.setLoading);
   const setRedirectPath = useAuthStore(s => s.setRedirectPath);
   const [email, setEmail] = React.useState('');

   if (!open) return null;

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
   {
      /* 테스트용으로 만든 이메일로만 로그인 */
   }
   // const handleTempLogin = async () => {
   //   if (!email.trim()) {
   //     alert("이메일을 입력해주세요.");
   //     return;
   //   }

   //   setLoading(true);
   //   setRedirectPath("/");

   //   try {
   //     // 입력된 이메일로 로그인 API 호출
   //     const response = await emailLogin(email.trim());

   //     // auth store에 사용자 정보 설정
   //     const login = useAuthStore.getState().login;
   //     login(response);

   //     setLoading(false);
   //     onClose();
   //     setEmail(""); // 입력 필드 초기화
   //   } catch (error) {
   //     console.error("이메일 로그인 실패:", error);
   //     setLoading(false);
   //     // 에러 처리: 사용자에게 알림
   //     alert("로그인에 실패했습니다. 이메일을 확인하고 다시 시도해주세요.");
   //   }
   // };

   return (
      <div style={{ position: 'fixed', inset: 0, zIndex: 1000 }}>
         <div
            onClick={onClose}
            style={{
               position: 'absolute',
               inset: 0,
               background: 'rgba(0,0,0,0.35)',
            }}
         />
         <div
            role="dialog"
            aria-modal="true"
            style={{
               position: 'relative',
               zIndex: 1001,
               width: 'min(26.25rem, 92vw)',
               margin: '25vh auto 0',
               background: '#fff',
               borderRadius: 16,
               padding: 24,
               boxShadow: '0 1.25rem 3.75rem rgba(0,0,0,0.25)',
            }}>
            <button
               onClick={onClose}
               aria-label="닫기"
               style={{
                  position: 'absolute',
                  top: 8,
                  right: 10,
                  border: 0,
                  background: 'transparent',
                  fontSize: 20,
                  color: '#666',
                  cursor: 'pointer',
                  padding: 4,
                  lineHeight: 1,
               }}>
               ×
            </button>
            <div style={{ textAlign: 'center', marginBottom: 12 }}>
               <div style={{ fontSize: 20, fontWeight: 800 }}>로그인</div>
               <div style={{ color: '#666', fontSize: 13, marginTop: 6 }}>소셜 계정으로 간편하게 시작하세요</div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
               <GoogleLoginButton onClick={handleGoogle} />
               <KakaoLoginButton onClick={handleKakao} />
               <NaverLoginButton onClick={handleNaver} />
               {/* 테스트용으로 만든 이메일로만 로그인 */}
               {/* <div style={{ margin: '0.625rem 0', textAlign: 'center' }}>
                  <div style={{ color: '#999', fontSize: 12, marginBottom: 8 }}>또는 이메일로 로그인</div>
               </div> */}

               {/* 테스트용으로 만든 이메일로만 로그인 */}
               {/* <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <input
                     type="email"
                     value={email}
                     onChange={e => setEmail(e.target.value)}
                     placeholder="이메일 주소를 입력하세요"
                     onKeyPress={e => {
                        if (e.key === 'Enter') {
                           handleTempLogin();
                        }
                     }}
                     style={{
                        padding: '0.75rem 1rem',
                        border: '0.0625rem solid #ddd',
                        borderRadius: 8,
                        fontSize: 14,
                        outline: 'none',
                        transition: 'border-color 0.2s',
                     }}
                     onFocus={e => {
                        e.target.style.borderColor = '#007bff';
                     }}
                     onBlur={e => {
                        e.target.style.borderColor = '#ddd';
                     }}
                  />
                  <button
                     onClick={handleTempLogin}
                     disabled={!email.trim()}
                     style={{
                        padding: '0.75rem 1rem',
                        border: '0.0625rem solid #007bff',
                        borderRadius: '0.5rem',
                        background: email.trim() ? '#007bff' : '#f8f9fa',
                        fontSize: '0.875rem',
                        fontWeight: 600,
                        color: email.trim() ? '#fff' : '#999',
                        cursor: email.trim() ? 'pointer' : 'not-allowed',
                        transition: 'all 0.2s',
                     }}
                     onMouseOver={e => {
                        if (email.trim()) {
                           e.target.style.background = '#0056b3';
                           e.target.style.borderColor = '#0056b3';
                        }
                     }}
                     onMouseOut={e => {
                        if (email.trim()) {
                           e.target.style.background = '#007bff';
                           e.target.style.borderColor = '#007bff';
                        }
                     }}>
                     이메일로 로그인
                  </button>
               </div> */}
            </div>
         </div>
      </div>
   );
}
