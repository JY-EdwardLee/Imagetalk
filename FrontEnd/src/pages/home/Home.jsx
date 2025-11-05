import { useEffect, useState, useCallback } from "react";
import { useAuthStore } from "../../store/auth";
import Intro from "../../assets/intro.svg";
import ChatList from "../chatlist/ChatList";
import { useChatStore } from "../../store/chatStore";
import { useParams, useNavigate, useLocation } from "react-router-dom";
import ChatRoom from "../chatroom/ChatRoom";
import ProjectCreateModal from "../chatlist/ProjectCreateModal";
import { useUserStore } from "../../store/userStore";
import AddChatIcon from "../../assets/add_chat.png";
import ChatIcon from "../../assets/chat.png";
import FriendIcon from "../../assets/friend.png";
import CalendarIcon from "../../assets/calendar.png";
import FileIcon from "../../assets/file.png";
import FriendPage from "../friend/FriendPage";
import PlanPage from "../daily/PlanPage";
import StoragePage from "../storage/StoragePage";

export default function Home() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(() => !!projectId || (location.state?.openSidebar === true));
  const SIDE_NAVBAR_HEIGHT = 60; // sidebar bottom navbar height (px)
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const setLoginModalOpen = useAuthStore((s) => s.setLoginModalOpen);

  const chats = useChatStore((s) => s.chats) || [];
  const [q, setQ] = useState("");
  const [projectOpen, setProjectOpen] = useState(false);

  // filter by project name or participant names
  const match = (room) => {
    if (!q) return true;
    const term = q.trim().toLowerCase();
    if (!term) return true;
    if (String(room.name || "").toLowerCase().includes(term)) return true;
    const parts = Array.isArray(room.participants) ? room.participants : [];
    for (const p of parts) {
      const nm = String(p?.nickname || p?.name || "").toLowerCase();
      if (nm && nm.includes(term)) return true;
    }
    return false;
  };

  const sortByLast = (arr) => [...arr].sort((a, b) => (b?.lastTs || 0) - (a?.lastTs || 0));
  const projects = sortByLast(chats.filter((c) => c.type === "project" && match(c)));
  const dms = sortByLast(chats.filter((c) => c.type === "dm" && match(c)));
  const invites = [];

  const profiles = useUserStore((s) => s.profiles);
  const friends = useUserStore((s) => s.friends);
  const addProjectChat = useChatStore((s) => s.addProjectChat);
  const setChatParticipants = useChatStore((s) => s.setChatParticipants);

  const handleCreateProject = useCallback(async (payload) => {
    try {
      const { name, invited_user_ids } = payload || {};
      const chat = addProjectChat?.({ name: name || '새 프로젝트' });
      if (chat?.id && Array.isArray(invited_user_ids)) {
        const ids = invited_user_ids.map((x) => Number(x)).filter((x) => !isNaN(x));
        const resolve = (uid) => {
          const p = profiles?.[uid] || friends?.find?.((f) => f.user_id === uid);
          if (p) return { user_id: uid, id: uid, name: p.name, nickname: p.nickname ?? p.name, profile_image: p.profile_image ?? '' };
          return { user_id: uid, id: uid };
        };
        const participants = ids.map((uid) => resolve(uid));
        setChatParticipants?.(chat.id, participants);
      }
      if (chat?.id) navigate(`/chat/${chat.id}`);
    } catch {
      const { name, invited_user_ids } = payload || {};
      const chat = addProjectChat?.({ name: name || '새 프로젝트' });
      if (chat?.id && Array.isArray(invited_user_ids)) {
        const ids = invited_user_ids.map((x) => Number(x)).filter((x) => !isNaN(x));
        const resolve = (uid) => {
          const p = profiles?.[uid] || friends?.find?.((f) => f.user_id === uid);
          if (p) return { user_id: uid, id: uid, name: p.name, nickname: p.nickname ?? p.name, profile_image: p.profile_image ?? '' };
          return { user_id: uid, id: uid };
        };
        const participants = ids.map((uid) => resolve(uid));
        setChatParticipants?.(chat.id, participants);
      }
      if (chat?.id) navigate(`/chat/${chat.id}`);
    } finally {
      setProjectOpen(false);
    }
  }, [addProjectChat, setChatParticipants, profiles, friends, navigate]);

  useEffect(() => {
    if (projectId) setOpen(true);
  }, [projectId]);

  // Open sidebar when arriving from chat with state { openSidebar: true }
  useEffect(() => {
    const p = location?.pathname || "/";
    // Always show sidebar on non-chat pages, or when explicitly requested via state
    if (!projectId && (location?.state?.openSidebar || p === "/" || p.startsWith("/friend") || p.startsWith("/daily") || p.startsWith("/storage"))) {
      setOpen(true);
    }
  }, [location?.state?.openSidebar, location?.pathname, projectId]);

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
            marginLeft: 12,
          }}
        >
          ≡
        </button>
        {open && (
          <div style={{ color: "#111", fontSize: 12, display: "flex", flexDirection: "column", gap: 6, flex: 1, minHeight: 0 }}>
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
            <div className="nice-scroll" style={{ overflowY: "auto", paddingRight: 2, flex: 1, paddingBottom: SIDE_NAVBAR_HEIGHT }}>
              {(!isAuthenticated) ? (
                <>
                  <div style={{ fontWeight: 800, fontSize: 14, margin: "10px 8px 6px" }}>
                    채팅 <span style={{ color: "#6b7280", fontWeight: 600 }}>0</span>
                  </div>
                  <div style={{ padding: "8px 12px", color: "#777", fontSize: 12 }}>
                    채팅을 시작하려면{' '}
                    <button onClick={() => navigate('/login')} style={{ border: 0, background: 'transparent', color: '#4E7AFE', cursor: 'pointer', padding: 0 }}>로그인</button>
                    하세요
                  </div>
                </>
              ) : (
                <>
                  <div style={{ fontWeight: 800, fontSize: 14, margin: "10px 8px 6px" }}>
                    채팅 <span style={{ color: "#6b7280", fontWeight: 600 }}>{projects.length}</span>
                  </div>
                  {projects.length === 0 ? (
                    <div style={{ padding: "8px 12px", color: "#777", fontSize: 12 }}>채팅이 없습니다</div>
                  ) : (
                    <ChatList items={projects} />
                  )}

                  <div style={{ fontWeight: 800, fontSize: 14, margin: "14px 8px 6px" }}>
                    초대 받은 채팅 <span style={{ color: "#6b7280", fontWeight: 600 }}>{invites.length}</span>
                  </div>
                  {invites.length === 0 ? (
                    <div style={{ padding: "8px 12px", color: "#777", fontSize: 12 }}>초대가 없습니다</div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column" }}>
                      {invites.map((iv) => (
                        <div key={iv.id} style={{ display: "flex", alignItems: "center", gap: 8, padding: "8px 10px" }}>
                          <div style={{ flex: 1 }}>
                            <div style={{ fontWeight: 700 }}>{iv.name}</div>
                            <div style={{ color: "#6b7280", fontSize: 12 }}>{iv.message || "채팅에 초대되었습니다."}</div>
                          </div>
                          <button aria-label="accept" title="수락" style={{ border: 0, background: "transparent", cursor: "pointer", color: "#2563eb", fontSize: 18 }}>✓</button>
                          <button aria-label="decline" title="거절" style={{ border: 0, background: "transparent", cursor: "pointer", color: "#6b7280", fontSize: 18 }}>✕</button>
                        </div>
                      ))}
                    </div>
                  )}

                  <div style={{ fontWeight: 800, fontSize: 14, margin: "14px 8px 6px" }}>
                    DM <span style={{ color: "#6b7280", fontWeight: 600 }}>{dms.length}</span>
                  </div>
                  {dms.length === 0 ? (
                    <div style={{ padding: "8px 12px", color: "#777" }}>채팅이 없습니다</div>
                  ) : (
                    <ChatList items={dms} />
                  )}
                </>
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
                <img src={AddChatIcon} alt="add chat" style={{ width: 24, height: 24 }} />
              </button>
            )}
            {/* Sidebar bottom navbar */}
            <div style={{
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
            }}>
              {[
                { key: "chat", path: "/", icon: ChatIcon, label: "채팅" },
                { key: "friend", path: "/friend", icon: FriendIcon, label: "친구" },
                { key: "daily", path: "/daily", icon: CalendarIcon, label: "일정" },
                { key: "storage", path: "/storage", icon: FileIcon, label: "서랍" },
              ].map((it) => {
                const active = it.key === 'chat'
                  ? (location.pathname === '/' || location.pathname.startsWith('/chat'))
                  : location.pathname.startsWith(it.path);
                return (
                  <button
                    key={it.key}
                    onClick={() => it.key === 'chat' ? navigate('/', { state: { openSidebar: true } }) : navigate(it.path)}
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
                      outline: active ? "2px solid rgba(78,122,254,0.12)" : "none",
                      backgroundColor: active ? "#eef2ff" : "transparent",
                    }}
                  >
                    <img src={it.icon} alt="" style={{ width: 20, height: 20, opacity: active ? 1 : 0.9 }} />
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </aside>

      <main style={{ flex: 1, position: "relative", overflow: "auto" }}>
        {(() => {
          const { projectId } = useParams();
          const path = location.pathname || "/";
          if (projectId) return <ChatRoom />;
          if (path.startsWith("/friend")) return <FriendPage />;
          if (path.startsWith("/daily")) return <PlanPage />;
          if (path.startsWith("/storage")) return <StoragePage />;
          return (
            <>
              <section style={{ maxWidth: 920, margin: "64px auto", padding: "0 24px", position: "relative", zIndex: 1 }}>
              </section>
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
