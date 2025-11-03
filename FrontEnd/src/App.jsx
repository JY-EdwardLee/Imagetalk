import './App.css';
import ChatRoom from './pages/chatroom/ChatRoom';
import ChatListPage from './pages/chatlist/ChatListPage';
import PlanPage from './pages/daily/PlanPage';
import FriendPage from './pages/friend/FriendPage';
import Navbar from './components/Navbar';
import StoragePage from './pages/storage/StoragePage';
import ChatImagePage from './pages/chatroom/ChatImagePage';
import Login from './pages/login/Login.jsx';
import SocialCallback from './pages/login/SocialCallback.jsx';
import SetupEmail from './pages/login/SetupEmail.jsx';
import KonvaTest from './pages/canvas/KonvaTest.jsx';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import { initSocket } from './socket/client';
import { tokenManager, getAuthHeaders } from './apis/Baseapi';
import { useUserStore } from './store/userStore';
import { useAuthStore } from './store/auth';

function AppContent() {
   const location = useLocation();
   const hideNavbar =
      location.pathname === '/konva-test' ||
      location.pathname === '/login' ||
      location.pathname === '/canvas' ||
      location.pathname.startsWith('/canvas/');

   // 로그인 관련 페이지가 아닐 때만 소켓 연결 유지
   const isAuthPage =
      location.pathname === '/login' || location.pathname.includes('/redirect') || location.pathname === '/setup-email';

   // 앱 로드시 토큰이 있으면 사용자 정보 수화
   useEffect(() => {
      const access = tokenManager.getAccessToken();
      if (!access) return;
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr';
      (async () => {
         try {
            const res = await fetch(`${apiBaseUrl}/auth/me`, {
               method: 'GET',
               credentials: 'include',
               headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
            });
            if (res.ok) {
               const me = await res.json();
               try {
                  useUserStore.getState().setMeFull(me);
               } catch (e) {
                  void e;
               }
               try {
                  useAuthStore.getState().setUser(me);
               } catch (e) {
                  void e;
               }
               try {
                  useAuthStore.getState().setAuthenticated(true);
               } catch (e) {
                  void e;
               }
            }
         } catch (e) {
            void e;
         }
      })();
   }, []);

   useEffect(() => {
      if (!isAuthPage) {
         // 소켓 초기화 (전역 싱글톤)
         initSocket({});
         console.log('Socket initialized from App');
      }

      // 앱 전체가 언마운트될 때만 소켓 연결 해제
      return () => {
         if (!isAuthPage) {
            // 전역 싱글톤 소켓은 유지 (페이지 전환 간 재사용)
            // 필요 시 특정 페이지에서 leave_room/leave_direct_chat 처리
         }
      };
   }, [isAuthPage]);

   return (
      <>
         {!hideNavbar && <Navbar />}
         <Routes>
            <Route path="/chatlist" element={<ChatListPage />} />
            <Route path="/chat/:projectId" element={<ChatRoom />} />
            <Route path="/chat/:projectId/image/:imageId" element={<ChatImagePage />} />
            <Route path="/chat/:projectId/daily" element={<PlanPage />} />
            <Route path="/chat/:projectId/storage" element={<StoragePage />} />
            <Route path="/daily" element={<PlanPage />} />
            <Route path="/friend" element={<FriendPage />} />
            <Route path="/storage" element={<StoragePage />} />
            <Route path="/login" element={<Login />} />
            <Route path="/:provider/redirect" element={<SocialCallback />} />
            <Route path="/setup-email" element={<SetupEmail />} />
            <Route path="/konva-test" element={<KonvaTest />} />
            <Route path="/canvas" element={<KonvaTest />} />
            <Route path="/canvas/:canvasId" element={<KonvaTest />} />
            <Route path="/" element={<Navigate to="/chatlist" replace />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
         </Routes>
      </>
   );
}

function App() {
   return <AppContent />;
}
export default App;
