import './App.css';
import ChatRoom from './pages/chatroom/ChatRoom';
import PlanPage from './pages/daily/PlanPage';
import FriendPage from './pages/friend/FriendPage';
import Navbar from './components/Navbar';
import StoragePage from './pages/storage/StoragePage';
import UserStoragePage from './pages/storage/UserStoragePage';
import ProjectStoragePage from './pages/storage/ProjectStoragePage';
import ChatImagePage from './pages/chatroom/ChatImagePage';
import Home from './pages/home/Home.jsx';
import LandingPage from './pages/landing/LandingPage.jsx';
import SocialCallback from './pages/login/SocialCallback.jsx';
import SetupEmail from './pages/login/SetupEmail.jsx';
import KonvaTest from './pages/canvas/KonvaTest.jsx';
import { ToastProvider } from './contexts/ToastContext';
import Toast from './components/Toast';
import { BrowserRouter, Routes, Route, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import { initSocket } from './socket/client';
import { useAuthStore } from './store/auth';
import { useNotificationStore } from './store/notificationStore';
import LoginModal from './components/LoginModal.jsx';
import AccessError from './components/AccessError.jsx';

function AppContent() {
   const location = useLocation();
   const navigate = useNavigate();
   const isAuthenticated = useAuthStore(s => s.isAuthenticated);
   const loginModalOpen = useAuthStore(s => s.loginModalOpen);
   const setLoginModalOpen = useAuthStore(s => s.setLoginModalOpen);
   const initialized = useAuthStore(s => s.initialized);
   const loading = useAuthStore(s => s.loading);
   const bootstrap = useAuthStore(s => s.bootstrap);
   const fetchNotifications = useNotificationStore(s => s.fetchNotifications);

   const forceOpenLogin = location.pathname === '/login';
   const hideNavbar =
      location.pathname === '/konva-test' ||
      location.pathname === '/canvas' ||
      location.pathname.startsWith('/canvas/');

   // 로그인 관련 페이지가 아닐 때만 소켓 연결 유지
   const isAuthPage =
      location.pathname === '/login' || location.pathname.includes('/redirect') || location.pathname === '/setup-email';

   useEffect(() => {
      if (!initialized) {
         bootstrap();
      }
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
   }, [isAuthPage, initialized, bootstrap]);

   useEffect(() => {
      if (!isAuthenticated || isAuthPage) {
         return;
      }

      void fetchNotifications();
   }, [location.pathname, isAuthenticated, isAuthPage, fetchNotifications]);

   const RequireAuth = ({ children }) => {
      const loc = useLocation();
      if (!initialized || loading) return <div />;
      if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: loc.pathname }} />;
      return children;
   };

   const LandingWithLoginOpen = () => {
      return <LandingPage />;
   };

   return (
      <ToastProvider>
         <>
            {!hideNavbar && <Navbar />}
            <LoginModal
               open={forceOpenLogin || loginModalOpen}
               onClose={() => {
                  setLoginModalOpen(false);
                  if (location.pathname === '/login') navigate('/');
               }}
            />
            <Routes>
               <Route path="/" element={<LandingPage />} />
               <Route
                  path="/chatlist"
                  element={
                     <RequireAuth>
                        <Home />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/chat/:projectId"
                  element={
                     <RequireAuth>
                        <Home />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/chat/:projectId/image/:imageId"
                  element={
                     <RequireAuth>
                        <ChatImagePage />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/chat/:projectId/daily"
                  element={
                     <RequireAuth>
                        <PlanPage />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/chat/:projectId/storage"
                  element={
                     <RequireAuth>
                        <ProjectStoragePage />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/daily"
                  element={
                     <RequireAuth>
                        <Home />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/friend"
                  element={
                     <RequireAuth>
                        <Home />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/storage"
                  element={
                     <RequireAuth>
                        <Home />
                     </RequireAuth>
                  }
               />
               <Route path="/login" element={<LandingWithLoginOpen />} />
               <Route path="/:provider/redirect" element={<SocialCallback />} />
               <Route path="/setup-email" element={<SetupEmail />} />
               <Route path="/konva-test" element={<KonvaTest />} />
               <Route
                  path="/canvas"
                  element={
                     <RequireAuth>
                        <KonvaTest />
                     </RequireAuth>
                  }
               />
               <Route
                  path="/canvas/:canvasId"
                  element={
                     <RequireAuth>
                        <KonvaTest />
                     </RequireAuth>
                  }
               />
               <Route path="*" element={<AccessError />} />
            </Routes>
            <Toast />
         </>
      </ToastProvider>
   );
}

function App() {
   return <AppContent />;
}
export default App;
