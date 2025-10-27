import { Routes, Route } from "react-router-dom";

import "./App.css";
import Login from "./pages/Login";
import ChatRoom from "./pages/chatroom/ChatRoom";
import ChatListPage from "./pages/chatlist/ChatListPage";
import PlanPage from "./pages/daily/PlanPage";
import FriendPage from "./pages/friend/FriendPage";
import Navbar from "./components/Navbar";
import StoragePage from "./pages/storage/StoragePage";
import ChatImagePage from "./pages/chatroom/ChatImagePage";

function App() {
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/chatlist" element={<ChatListPage />} />
        <Route path="/chat/:projectId" element={<ChatRoom />} />
        <Route path="/chat/:projectId/image/:imageId" element={<ChatImagePage />} />
        <Route path="/chat/:projectId/daily" element={<PlanPage />} />
        <Route path="/chat/:projectId/storage" element={<StoragePage />} />
        <Route path="/daily" element={<PlanPage />} />
        <Route path="/friend" element={<FriendPage />} />
        <Route path="/storage" element={<StoragePage />} />
      </Routes>
    </>
  );
}

export default App;

