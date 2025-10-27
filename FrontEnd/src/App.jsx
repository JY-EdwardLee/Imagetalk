import "./App.css";
import ChatRoom from "./pages/chatroom/ChatRoom";
import ChatListPage from "./pages/chatlist/ChatListPage";
import PlanPage from "./pages/daily/PlanPage";
import FriendPage from "./pages/friend/FriendPage";
import Navbar from "./components/Navbar";
import StoragePage from "./pages/storage/StoragePage";
import ChatImagePage from "./pages/chatroom/ChatImagePage";
import Login from "./pages/login/Login.jsx";
import GoogleCallback from "./pages/login/GoogleCallback.jsx";
import KonvaTest from "./pages/canvas/KonvaTest.jsx";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useEffect } from "react";
import { useChatStore } from "./store/chatStore";

function App() {
  const recomputeChatsMeta = useChatStore((s) => s.recomputeChatsMeta);
  useEffect(() => {
    recomputeChatsMeta();
  }, [recomputeChatsMeta]);
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/chatlist" element={<ChatListPage />} />
        <Route path="/chat/:projectId" element={<ChatRoom />} />
        <Route
          path="/chat/:projectId/image/:imageId"
          element={<ChatImagePage />}
        />
        <Route path="/chat/:projectId/daily" element={<PlanPage />} />
        <Route path="/chat/:projectId/storage" element={<StoragePage />} />
        <Route path="/daily" element={<PlanPage />} />
        <Route path="/friend" element={<FriendPage />} />
        <Route path="/storage" element={<StoragePage />} />
        <Route path="/login" element={<Login />} />
        <Route path="/google/redirect" element={<GoogleCallback />} />
        <Route path="/konva-test" element={<KonvaTest />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </>
  );
}
export default App;
