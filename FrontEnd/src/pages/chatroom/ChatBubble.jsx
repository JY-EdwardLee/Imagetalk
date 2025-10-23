import "./ChatBubble.css";

// 말풍선
const ChatBubble = ({ message, isMine = false, name, avatarUrl }) => {
  return (
    <div className={`bubble ${isMine ? "bubble--right" : "bubble--left"}`}>
      {!isMine && (
        <div className="bubble__avatar">
          {avatarUrl ? (
            <img
              src={avatarUrl}
              alt={name || "avatar"}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          ) : (
            <span style={{ fontSize: 12, color: "#444" }}>
              {name ? name[0] : "U"}
            </span>
          )}
        </div>
      )}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: isMine ? "flex-end" : "flex-start",
        }}
      >
        {!isMine && name && <div className="bubble__meta">{name}</div>}
        <div className="bubble__body">{message?.content}</div>
      </div>
    </div>
  );
};

export default ChatBubble;
