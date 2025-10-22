// 각각 채팅 
import ProjectImage from "./ProjectImage";
import "./ChatList.css";

const ChatList = ({ items = [] }) => {
  return (
    <div className="chat-list">
      {items.map((it) => (
        <div key={it.id} className="chat-list__row">
          <ProjectImage unread={it.unread} />
          <div className="chat-list__spacer" />
          <div className="chat-list__text">
            <div className="chat-list__title">{it.title}</div>
            <div className="chat-list__last">{it.lastMessage}</div>
          </div>
          <div className="chat-list__time">{it.lastTime}</div>
        </div>
      ))}
    </div>
  );
};

export default ChatList
