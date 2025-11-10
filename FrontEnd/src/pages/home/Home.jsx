import { useEffect, useState, useCallback } from "react";
import { useAuthStore } from "../../store/auth";
import Intro from "../../assets/intro.svg";
import ChatList from "../chatlist/ChatList";
import { useChatStore } from "../../store/chatStore";
import { useParams, useNavigate, useLocation } from "react-router-dom";
import ChatRoom from "../chatroom/ChatRoom";
import ProjectCreateModal from "../chatlist/ProjectCreateModal";
import { useUserStore } from "../../store/userStore";
import { createProject } from "../../apis/chatApi";
import AddChatIcon from "../../assets/add_chat.png";
import SideNav from "../../components/SideNav";
import FriendPage from "../friend/FriendPage";
import PlanPage from "../daily/PlanPage";
import StoragePage from "../storage/StoragePage";
import { listMyChats } from "../../apis/chatApi";

export default function Home() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  const chats = useChatStore((s) => s.chats) || [];
  const chatListOpen = useChatStore((s) => s.chatListOpen);
  const [q, setQ] = useState("");
  const [projectOpen, setProjectOpen] = useState(false);
  const [channelOpen, setChannelOpen] = useState(true);
  const [invitedOpen, setInvitedOpen] = useState(true);
  const [dmOpen, setDmOpen] = useState(true);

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

  // projectId가 있을 때는 채팅방 리스트 자동 열기 제거 (사용자가 수동 제어)

  // 비로그인 상태는 App.jsx에서 처리

  return (
    <div style={{ display: "flex", height: isAuthenticated ? "calc(100vh - 49px)" : "100vh" }}>
      {/* 세로 아이콘 네비게이션 (로그인 시에만) */}
      {isAuthenticated && <SideNav />}

      {/* 채팅방 리스트 영역 (채널 선택 시만 표시) */}
      {(location.pathname === "/chatlist" || location.pathname.startsWith("/chat")) && chatListOpen && (
        <aside
          style={{
            width: 320,
            background: "#ffffffff",
            borderRight: "1px solid #e2e8f0",
            padding: 12,
            display: "flex",
            flexDirection: "column",
            position: "relative",
          }}
        >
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
              }}
            >
              {/* 채널 섹션 */}
              <div style={{ marginBottom: 12 }}>
                <button
                  onClick={() => setChannelOpen((v) => !v)}
                  style={{
                    width: "100%",
                    border: 0,
                    background: "transparent",
                    padding: "8px 4px",
                    display: "flex",
                    alignItems: "center",
                    gap: 6,
                    cursor: "pointer",
                    fontSize: 12,
                    fontWeight: 600,
                    color: "#111",
                  }}
                >
                  <span style={{ transform: channelOpen ? "rotate(90deg)" : "rotate(0deg)", transition: "transform 0.2s" }}>▶</span>
                  채널
                </button>
                {channelOpen && (
                  projects.length > 0 ? (
                    <ChatList items={projects} />
                  ) : (
                    <div style={{ padding: "12px 8px", fontSize: 11, color: "#999" }}>
                      참여하고 있는 채널이 없습니다.
                    </div>
                  )
                )}
              </div>

              {/* 초대받은 채널 섹션 */}
              <div style={{ marginBottom: 12 }}>
                <button
                  onClick={() => setInvitedOpen((v) => !v)}
                  style={{
                    width: "100%",
                    border: 0,
                    background: "transparent",
                    padding: "8px 4px",
                    display: "flex",
                    alignItems: "center",
                    gap: 6,
                    cursor: "pointer",
                    fontSize: 12,
                    fontWeight: 600,
                    color: "#111",
                  }}
                >
                  <span style={{ transform: invitedOpen ? "rotate(90deg)" : "rotate(0deg)", transition: "transform 0.2s" }}>▶</span>
                  초대받은 채널
                </button>
                {invitedOpen && (
                  <div style={{ padding: "12px 8px", fontSize: 11, color: "#999" }}>
                    초대받은 채널이 없습니다.
                  </div>
                )}
              </div>

              {/* DM 섹션 */}
              <div style={{ marginBottom: 12 }}>
                <button
                  onClick={() => setDmOpen((v) => !v)}
                  style={{
                    width: "100%",
                    border: 0,
                    background: "transparent",
                    padding: "8px 4px",
                    display: "flex",
                    alignItems: "center",
                    gap: 6,
                    cursor: "pointer",
                    fontSize: 12,
                    fontWeight: 600,
                    color: "#111",
                  }}
                >
                  <span style={{ transform: dmOpen ? "rotate(90deg)" : "rotate(0deg)", transition: "transform 0.2s" }}>▶</span>
                  DM
                </button>
                {dmOpen && (
                  dms.length > 0 ? (
                    <ChatList items={dms} />
                  ) : (
                    <div style={{ padding: "12px 8px", fontSize: 11, color: "#999" }}>
                      참여하고 있는 DM이 없습니다.
                    </div>
                  )
                )}
              </div>
            </div>
            <button
              onClick={() => setProjectOpen(true)}
              title="새 채팅 만들기"
              aria-label="새 채팅 만들기"
              style={{
                position: "absolute",
                right: 16,
                bottom: 12,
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
          </div>
        </aside>
      )}

      {/* 메인 콘텐츠 영역 */}
      <main style={{ flex: 1, position: "relative", overflow: "auto" }}>
        {(() => {
          const path = location.pathname || "/";
          if (projectId) return <ChatRoom />;
          if (path.startsWith("/friend")) return <FriendPage />;
          if (path.startsWith("/daily")) return <PlanPage />;
          if (path.startsWith("/storage")) return <StoragePage />;
          // 채널 홈 (채팅방 선택 안 됨)
          return (
            <>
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
