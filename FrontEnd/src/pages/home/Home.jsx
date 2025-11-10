import { useEffect, useState, useCallback } from "react";
import { useAuthStore } from "../../store/auth";
import Intro from "../../assets/intro.svg";
import "./Home.css";
import ChatList from "../chatlist/ChatList";
import { useChatStore } from "../../store/chatStore";
import { useParams, useNavigate, useLocation } from "react-router-dom";
import ChatRoom from "../chatroom/ChatRoom";
import ProjectCreateModal from "../chatlist/ProjectCreateModal";
import { useUserStore } from "../../store/userStore";
import { createProject } from "../../apis/chatApi";
import AddChatIcon from "../../assets/add_chat.png";
import ChatIcon from "../../assets/chat.png";
import FriendIcon from "../../assets/friend.png";
import CalendarIcon from "../../assets/calendar.png";
import FileIcon from "../../assets/file.png";
import FriendPage from "../friend/FriendPage";
import PlanPage from "../daily/PlanPage";
import StoragePage from "../storage/StoragePage";
import { listMyChats } from "../../apis/chatApi";

export default function Home() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(true);
  const SIDE_NAVBAR_HEIGHT = 60; // sidebar bottom navbar height (px)
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  const chats = useChatStore((s) => s.chats) || [];
  const [q, setQ] = useState("");
  const [projectOpen, setProjectOpen] = useState(false);

  // filter by project name or participant names
  const match = (room) => {
    if (!q) return true;
    const term = q.trim().toLowerCase();
    if (!term) return true;

    // 채팅방 제목 검색
    if (
      String(room.name || "")
        .toLowerCase()
        .includes(term)
    )
      return true;

    // 참여자 검색 - 더 강력한 검색 로직
    const parts = Array.isArray(room.participants) ? room.participants : [];

    // 디버깅을 위한 로그 (실제 운영에서는 제거 가능)
    console.log(
      `Searching for "${term}" in room "${room.name}" with ${parts.length} participants`,
    );

    for (const p of parts) {
      // 닉네임, 이름, 이메일 등 다양한 필드에서 검색
      const searchFields = [
        p?.nickname || "",
        p?.name || "",
        p?.email || "",
        String(p?.user_id || ""), // 사용자 ID로도 검색 가능
      ];

      for (const field of searchFields) {
        if (field && field.toLowerCase().includes(term)) {
          console.log(`Found match: ${field} in room ${room.name}`);
          return true;
        }
      }
    }

    return false;
  };

  const sortByLast = (arr) =>
    [...arr].sort((a, b) => {
      const aTs = a?.lastTs || 0;
      const bTs = b?.lastTs || 0;

      // 둘 다 대화 내용이 없으면 원래 순서 유지
      if (aTs === 0 && bTs === 0) return 0;
      // a만 대화 내용이 없으면 a를 뒤로
      if (aTs === 0) return 1;
      // b만 대화 내용이 없으면 b를 뒤로
      if (bTs === 0) return -1;
      // 둘 다 대화 내용이 있으면 최신 순으로 정렬
      return bTs - aTs;
    });
  const projects = sortByLast(chats.filter((c) => !c.is_private && match(c)));
  const dms = sortByLast(chats.filter((c) => c.is_private && match(c)));

  const profiles = useUserStore((s) => s.profiles);
  const friends = useUserStore((s) => s.friends);
  const addProjectChat = useChatStore((s) => s.addProjectChat);
  const setChatParticipants = useChatStore((s) => s.setChatParticipants);
  const hydrateProjects = useChatStore((s) => s.hydrateProjects);
  const meId = useUserStore((s) => s.me?.user_id);

  // 백엔드에서 채팅방 목록 가져오기
  useEffect(() => {
    if (isAuthenticated && meId) {
      const fetchChats = async () => {
        try {
          const res = await listMyChats(meId);
          if (res) {
            hydrateProjects(res);
          }
        } catch (error) {
          console.error("채팅방 목록을 불러오는데 실패했습니다:", error);
        }
      };
      fetchChats();
    }
  }, [isAuthenticated, meId, hydrateProjects]);

  const handleCreateProject = useCallback(
    async (payload) => {
      try {
        const { name, description, participant_emails } = payload || {};
        const result = await createProject(meId, {
          name,
          description,
          participant_emails,
        });
        // 백엔드에서 반환한 project_id로 채팅방 목록 새로고침
        await hydrateProjects();
        return result; // ProjectCreateModal에서 navigate에 사용
      } catch (e) {
        console.error("프로젝트 생성 실패", e);
        throw e;
      }
    },
    [meId, hydrateProjects],
  );

  useEffect(() => {
    if (projectId) setOpen(true);
  }, [projectId]);

  // 비로그인 상태: 사이드바 없이 랜딩 화면 표시
  if (!isAuthenticated) {
    return (
      <div className="landing-root">
        <img src={Intro} alt="" aria-hidden className="landing-illustration" />
        <section className="landing-section">
          <div className="landing-title">
            <span style={{ color: "#4E7AFE" }}>이미지톡</span>
            <span>과 함께 </span>
            <span style={{ color: "#4E7AFE" }}>어디서든 피드백</span>
            <span>을 시작해보세요.</span>
          </div>
          <p className="landing-desc">
            이미지톡은 다국어 번역과 이미지 협업을 지원하는 메신저입니다.
          </p>
          <div className="landing-actions">
            <button onClick={() => navigate("/login")} className="btn-primary">
              로그인
            </button>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", height: "calc(100vh - 49px)" }}>
      <aside
        style={{
          width: open ? 320 : 60,
          transition: "width 0.25s ease",
          background: "#f5f8ffff",
          borderRight: "1px solid #e2e8f0",
          padding: 12,
          display: "flex",
          flexDirection: "column",
          position: "relative",
        }}
      >
        <button
          onClick={() => setOpen((v) => !v)}
          aria-label="toggle"
          style={{
            border: 0,
            background: "transparent",
            fontSize: 22,
            cursor: "pointer",
            marginBottom: 12,
          }}
        >
          ≡
        </button>
        {open && (
          <div
            style={{
              color: "#111",
              fontSize: 12,
              display: "flex",
              flexDirection: "column",
              gap: 6,
              flex: 1,
              minHeight: 0,
            }}
          >
            <div style={{ position: "relative", margin: "4px 8px 12px" }}>
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="채팅방을 검색해보세요."
                style={{
                  width: "100%",
                  border: "1px solid #d0d7e2",
                  background: "#ffffffff",
                  borderRadius: 10,
                  padding: "10px 12px",
                  outline: "none",
                }}
              />
            </div>
            <div
              className="nice-scroll"
              style={{
                overflowY: "auto",
                paddingRight: 2,
                flex: 1,
                paddingBottom: SIDE_NAVBAR_HEIGHT,
              }}
            >
              {!isAuthenticated ? (
                <>
                  <div
                    style={{
                      fontWeight: 800,
                      fontSize: 14,
                      margin: "10px 8px 6px",
                    }}
                  >
                    채팅{" "}
                    <span style={{ color: "#6b7280", fontWeight: 600 }}>0</span>
                  </div>
                  <div
                    style={{ padding: "8px 12px", color: "#777", fontSize: 12 }}
                  >
                    채팅을 시작하려면{" "}
                    <button
                      onClick={() => navigate("/login")}
                      style={{
                        border: 0,
                        background: "transparent",
                        color: "#4E7AFE",
                        cursor: "pointer",
                        padding: 0,
                      }}
                    >
                      로그인
                    </button>
                    하세요
                  </div>
                </>
              ) : (
                <ChatList items={[...projects, ...dms]} />
              )}
            </div>
            {isAuthenticated && (
              <button
                onClick={() => setProjectOpen(true)}
                title="새 채팅 만들기"
                aria-label="새 채팅 만들기"
                style={{
                  position: "absolute",
                  right: 16,
                  bottom: SIDE_NAVBAR_HEIGHT + 12,
                  width: 44,
                  height: 44,
                  borderRadius: 12,
                  border: "1px solid #e2e8f0",
                  background: "#fff",
                  boxShadow: "0 6px 24px rgba(0,0,0,0.08)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  cursor: "pointer",
                }}
              >
                <img
                  src={AddChatIcon}
                  alt="add chat"
                  style={{ width: 24, height: 24 }}
                />
              </button>
            )}
            {/* Sidebar bottom navbar */}
            <div
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                bottom: 0,
                height: SIDE_NAVBAR_HEIGHT,
                borderTop: "1px solid #e5e7eb",
                background: "#fff",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-around",
                padding: "0 8px",
                zIndex: 2,
              }}
            >
              {[
                { key: "chat", path: "/", icon: ChatIcon, label: "채팅" },
                {
                  key: "friend",
                  path: "/friend",
                  icon: FriendIcon,
                  label: "친구",
                },
                {
                  key: "daily",
                  path: "/daily",
                  icon: CalendarIcon,
                  label: "일정",
                },
                {
                  key: "storage",
                  path: "/storage",
                  icon: FileIcon,
                  label: "서랍",
                },
              ].map((it) => {
                const active =
                  it.key === "chat"
                    ? location.pathname === "/" ||
                      location.pathname.startsWith("/chat")
                    : location.pathname.startsWith(it.path);
                return (
                  <button
                    key={it.key}
                    onClick={() =>
                      it.key === "chat"
                        ? navigate("/", { state: { openSidebar: true } })
                        : navigate(it.path)
                    }
                    title={it.label}
                    aria-label={it.label}
                    style={{
                      border: 0,
                      background: "transparent",
                      cursor: "pointer",
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      gap: 6,
                      padding: 6,
                      borderRadius: 10,
                      color: active ? "#4E7AFE" : "#6b7280",
                      outline: active
                        ? "2px solid rgba(78,122,254,0.12)"
                        : "none",
                      backgroundColor: active ? "#eef2ff" : "transparent",
                    }}
                  >
                    <img
                      src={it.icon}
                      alt=""
                      style={{
                        width: 20,
                        height: 20,
                        opacity: active ? 1 : 0.9,
                      }}
                    />
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </aside>

      <main style={{ flex: 1, position: "relative", overflow: "auto" }}>
        {(() => {
          const path = location.pathname || "/";
          if (projectId) return <ChatRoom />;
          if (path.startsWith("/friend")) return <FriendPage />;
          if (path.startsWith("/daily")) return <PlanPage />;
          if (path.startsWith("/storage")) return <StoragePage />;
          return (
            <>
              <section
                style={{
                  maxWidth: 920,
                  margin: "64px auto",
                  padding: "0 24px",
                  position: "relative",
                  zIndex: 1,
                }}
              ></section>
              <img
                src={Intro}
                alt=""
                aria-hidden
                style={{
                  position: "absolute",
                  top: "50%",
                  left: "50%",
                  transform: "translate(-50%, -45%)",
                  width: "min(820px, 82vw)",
                  maxHeight: "72vh",
                  opacity: 1,
                  pointerEvents: "none",
                  userSelect: "none",
                  zIndex: 0,
                }}
              />
              <div
                style={{
                  position: "absolute",
                  top: "42%",
                  left: "50%",
                  transform: "translate(-50%, -160%)",
                  textAlign: "center",
                  zIndex: 2,
                  padding: "0 16px",
                  lineHeight: 1.3,
                  fontWeight: 800,
                  color: "#000",
                  fontSize: "clamp(18px, 3.4vw, 28px)",
                  whiteSpace: "nowrap",
                }}
              >
                <span style={{ color: "#4E7AFE" }}>이미지톡</span>
                <span>과 함께 </span>
                <span style={{ color: "#4E7AFE" }}>어디서든 피드백</span>
                <span>을 시작해보세요.</span>
                <h3></h3>
              </div>
            </>
          );
        })()}
      </main>

      {projectOpen && (
        <ProjectCreateModal
          onClose={() => setProjectOpen(false)}
          onCreate={handleCreateProject}
        />
      )}
    </div>
  );
}
