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

  // 하드코딩된 채팅 목록 3개
  const chats = useMemo(
    () => [
      {
        id: 1,
        type: "project", // 프로젝트(채널)
        title: "프로젝트 A",
        lastMessage: "이미지를 보냈습니다.",
        lastTime: "오늘 11:08",
        unread: 2,
      },
      {
        id: 2,
        type: "dm", // 1:1 채팅방
        title: "싸피1",
        lastMessage: "피드백 부탁드립니다.",
        lastTime: "어제",
        unread: 0,
      },
      {
        id: 3,
        type: "project",
        title: "채널-디자인",
        lastMessage: "내일 회의 일정 공유드려요.",
        lastTime: "어제",
        unread: 7,
      },
    ],
    []
  );

  const filtered = useMemo(() => {
    if (activeTab === "project") return chats.filter((c) => c.type === "project");
    if (activeTab === "dm") return chats.filter((c) => c.type === "dm");
    return chats; // all
  }, [activeTab, chats]);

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
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#333" strokeWidth="2">
              <rect x="3" y="5" width="18" height="14" rx="2" ry="2"></rect>
              <polyline points="3,7 12,13 21,7"></polyline>
            </svg>
            {hasNewInvite && <span className="chatlist-page__invite-badge">N</span>}
          </button>
        </div>
      </div>

      <ChatList items={filtered} />

      {inviteOpen && <InviteModal onClose={() => setInviteOpen(false)} />}
      {projectOpen && <ProjectCreateModal onClose={() => setProjectOpen(false)} />}
    </div>
  );
}

export default ChatListPage
