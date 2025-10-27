// 각각 채팅
import { Link } from "react-router-dom";
import ProjectImage from "./ProjectImage";
import "./ChatList.css";

const ChatList = ({ items = [] }) => {
  return (
    <div className="chat-list">
      {items.map((it) => (
        <Link
          key={it.id}
          to={`/chat/${it.id}`}
          state={{ title: it.name, type: it.type, projectId: it.id }}
          className="chat-list__row"
          style={{ textDecoration: "none", color: "inherit" }}
        >
          <ProjectImage unread={it.unread} />
          <div className="chat-list__spacer" />
          <div className="chat-list__text">
            <div className="chat-list__title">{it.name}</div>
            <div className="chat-list__last">
              {it.lastMessage || "대화 내용이 없습니다."}
            </div>
          </div>
          <div className="chat-list__time">{it.lastTime}</div>
        </Link>
      ))}
    </div>
  );
};

export default ChatList;
