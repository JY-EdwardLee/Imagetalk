import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { io } from "socket.io-client";
import ChatBubble from "./ChatBubble";
import ChatField from "./ChatField";
import ChatSidePanel from "./ChatSidePanel";
import "./ChatRoom.css";

const SOCKET_URL = import.meta.env.VITE_SOCKET_URL || "http://localhost:3000";

const ChatRoom = () => {
  const { projectId } = useParams();
  const location = useLocation();
  const headerTitle = location.state?.title || `프로젝트 #${projectId}`;
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const participants = [
    { id: 1, name: "김싸피", isOwner: true, avatarUrl: "" },
    { id: 2, name: "이작가", isOwner: false, avatarUrl: "" },
    { id: 3, name: "박작가", isOwner: false, avatarUrl: "" },
  ];
  const socketRef = useRef(null);
  const myUserId = useMemo(() => 1, []);

  useEffect(() => {
    const socket = io(SOCKET_URL, {
      transports: ["websocket"],
      withCredentials: true,
    });
    socketRef.current = socket;

    socket.on("connect", () => {
      socket.emit("room:join", { project_id: Number(projectId) });
    });

    socket.on("message:new", (msg) => {
      setMessages((prev) => [...prev, msg]);
    });

    return () => {
      socket.emit("room:leave", { project_id: Number(projectId) });
      socket.disconnect();
      socketRef.current = null;
    };
  }, [projectId]);

  const handleSend = () => {
    const content = input.trim();
    if (!content || !socketRef.current) return;

    const payload = {
      message_id: Date.now(),
      project_id: Number(projectId),
      sender_id: myUserId,
      content,
      message_type: "TEXT",
      reply_to: null,
      is_deleted: false,
      is_updated: false,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };

    socketRef.current.emit("message:send", payload);
    setMessages((prev) => [...prev, payload]);
    setInput("");
  };

  return (
    <div className="chatroom">
      <div className="chatroom__header">
        <Link to="/chatlist" aria-label="back" className="chatroom__back">
          ←
        </Link>
        <div className="chatroom__title">{headerTitle}</div>
        <button
          aria-label="menu"
          onClick={() => setMenuOpen((v) => !v)}
          className="chatroom__menu"
        >
          ≡
        </button>
        <ChatSidePanel
          open={menuOpen}
          title={headerTitle}
          myUserId={myUserId}
          participants={participants}
          onClose={() => setMenuOpen(false)}
          projectId={Number(projectId)}
        />
      </div>

      <div className="chatroom__body">
        {messages.map((m) => (
          <ChatBubble
            key={m.message_id}
            message={m}
            isMine={m.sender_id === myUserId}
            name={m.sender_name}
            avatarUrl={m.sender_avatar}
          />
        ))}
      </div>

      <div className="chatroom__field">
        <ChatField
          value={input}
          onChange={setInput}
          onSend={handleSend}
          placeholder="메시지 입력"
        />
      </div>
    </div>
  );
};

export default ChatRoom;
