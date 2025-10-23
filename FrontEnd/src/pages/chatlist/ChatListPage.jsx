// 채팅 목록 페이지
import ProjectCreateModal from "./ProjectCreateModal";
import InviteModal from "./InviteModal";
import ChatTab from "./ChatTab";
import ChatList from "./ChatList";
import { useMemo, useState } from "react";
import "./ChatListPage.css";

const ChatListPage = () => {
  const [activeTab, setActiveTab] = useState("all"); // all | project | dm
  const [inviteOpen, setInviteOpen] = useState(false);
  const [projectOpen, setProjectOpen] = useState(false);
  // 새로운 초대 알림 여부. true면 탭 우측 메일 아이콘에 'N' 뱃지
  const [hasNewInvite, setHasNewInvite] = useState(true);

  // 채팅 목록 상태 (초기 데이터 3개)
  const [chats, setChats] = useState([
    {
      id: 1,
      type: "project", // 프로젝트(채널)
      name: "프로젝트 A",
      lastMessage: "이미지를 보냈습니다.",
      lastTime: "오늘 11:08",
      lastTs: Date.now() - 1000 * 60 * 30,
      unread: 2,
    },
    {
      id: 2,
      type: "dm", // 1:1 채팅방
      name: "싸피1",
      lastMessage: "피드백 부탁드립니다.",
      lastTime: "어제",
      lastTs: Date.now() - 1000 * 60 * 60 * 24,
      unread: 0,
    },
    {
      id: 3,
      type: "project",
      name: "채널-디자인",
      lastMessage: "내일 회의 일정 공유드려요.",
      lastTime: "어제",
      lastTs: Date.now() - 1000 * 60 * 60 * 12,
      unread: 7,
    },
  ]);

  const filtered = useMemo(() => {
    const base =
      activeTab === "project"
        ? chats.filter((c) => c.type === "project")
        : activeTab === "dm"
          ? chats.filter((c) => c.type === "dm")
          : chats;
    return [...base].sort((a, b) => (b.lastTs || 0) - (a.lastTs || 0));
  }, [activeTab, chats]);

  const handleCreateProject = (payload) => {
    const { name } = payload;
    const newItem = {
      id: Date.now(),
      type: "project",
      name: name || "새 프로젝트",
      lastMessage: "",
      lastTime: "방금",
      lastTs: Date.now(),
      unread: 0,
    };
    setChats((prev) => [...prev, newItem]);
    setProjectOpen(false);
  };

  return (
    <div className="chatlist-page">
      <div className="chatlist-page__header">
        <ChatTab activeTab={activeTab} onChangeTab={setActiveTab} />
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button
            aria-label="프로젝트 생성"
            className="chatlist-page__create-btn"
            onClick={() => setProjectOpen(true)}
          >
            프로젝트 생성
          </button>
          <button
            aria-label="초대 알림"
            title="초대 알림"
            className="chatlist-page__invite-btn"
            onClick={() => setInviteOpen(true)}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#333"
              strokeWidth="2"
            >
              <rect x="3" y="5" width="18" height="14" rx="2" ry="2"></rect>
              <polyline points="3,7 12,13 21,7"></polyline>
            </svg>
            {hasNewInvite && (
              <span className="chatlist-page__invite-badge">N</span>
            )}
          </button>
        </div>
      </div>

      <ChatList items={filtered} />

      {inviteOpen && <InviteModal onClose={() => setInviteOpen(false)} />}
      {projectOpen && (
        <ProjectCreateModal
          onClose={() => setProjectOpen(false)}
          onCreate={handleCreateProject}
        />
      )}
    </div>
  );
};

export default ChatListPage;
