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
import { initSocket, connectSocket, disconnectSocket } from './utils/socket';

function AppContent() {
   const location = useLocation();
   const hideNavbar =
      location.pathname === '/konva-test' || location.pathname === '/canvas' || location.pathname === '/login';
   
   // 로그인 관련 페이지가 아닐 때만 소켓 연결 유지
   const isAuthPage = location.pathname === '/login' || 
                      location.pathname.includes('/redirect') || 
                      location.pathname === '/setup-email';

   useEffect(() => {
      if (!isAuthPage) {
         // 소켓 초기화 및 연결
         initSocket();
         connectSocket();
         console.log('Socket connection initiated from App');
      }

      // 앱 전체가 언마운트될 때만 소켓 연결 해제
      return () => {
         if (!isAuthPage) {
            disconnectSocket();
            console.log('Socket disconnected from App');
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
