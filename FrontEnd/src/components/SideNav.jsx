// 세로 아이콘 네비게이션
import { useNavigate, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { useChatStore } from "../store/chatStore";
import ChatIcon from "../assets/chat.png";
import FriendIcon from "../assets/friend.png";
import CalendarIcon from "../assets/calendar.png";
import FileIcon from "../assets/file.png";

const SideNav = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const toggleChatList = useChatStore((s) => s.toggleChatList);
  const setChatListOpen = useChatStore((s) => s.setChatListOpen);

  const [isNarrow, setIsNarrow] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.matchMedia && window.matchMedia("(max-width: 420px)").matches;
  });

  useEffect(() => {
    if (!window.matchMedia) return;
    const mq = window.matchMedia("(max-width: 420px)");
    const handler = (e) => setIsNarrow(e.matches);
    // initialize
    setIsNarrow(mq.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  const navItems = [
    { key: "chat", path: "/chatlist", icon: ChatIcon, label: "채널" },
    { key: "friend", path: "/friend", icon: FriendIcon, label: "친구" },
    { key: "daily", path: "/daily", icon: CalendarIcon, label: "캘린더" },
    { key: "storage", path: "/storage", icon: FileIcon, label: "보관함" },
  ];

  return (
    <aside
      style={
        isNarrow
          ? {
              position: "fixed",
              bottom: 0,
              left: 0,
              right: 0,
              height: 56,
              width: "100%",
              background: "#ffffffff",
              borderTop: "1px solid #e2e8f0",
              display: "flex",
              flexDirection: "row",
              alignItems: "center",
              justifyContent: "space-around",
              paddingTop: 0,
              paddingBottom: 8,
              gap: 0,
              zIndex: 50,
            }
          : {
              width: 60,
              background: "#ffffffff",
              borderRight: "1px solid #e2e8f0",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              paddingTop: 12,
              gap: 8,
            }
      }
    >
      {navItems.map((item) => {
        const active =
          item.key === "chat"
            ? location.pathname === "/chatlist" || location.pathname.startsWith("/chat")
            : location.pathname.startsWith(item.path);

        return (
          <button
            key={item.key}
            onClick={() => {
              if (item.key === "chat") {
                // 채널 아이콘: 이미 /chatlist에 있으면 토글, 아니면 이동
                if (location.pathname === "/chatlist" || location.pathname.startsWith("/chat")) {
                  toggleChatList();
                } else {
                  navigate(item.path);
                  setChatListOpen(true);
                }
              } else {
                navigate(item.path);
              }
            }}
            title={item.label}
            aria-label={item.label}
            style={{
              border: 0,
              background: active ? "#eef2ff" : "transparent",
              cursor: "pointer",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: isNarrow ? 2 : 4,
              padding: isNarrow ? "6px 4px" : "8px 6px",
              borderRadius: 8,
              color: active ? "#4E7AFE" : "#6b7280",
              width: isNarrow ? 64 : 48,
              outline: active ? "2px solid rgba(78,122,254,0.12)" : "none",
            }}
          >
            <img
              src={item.icon}
              alt={item.label}
              style={{
                width: isNarrow ? 22 : 20,
                height: isNarrow ? 22 : 20,
                filter: active ? "none" : "grayscale(100%) opacity(0.6)",
              }}
            />
            <span style={{ fontSize: 10, fontWeight: 500 }}>{item.label}</span>
          </button>
        );
      })}
    </aside>
  );
};

export default SideNav;
