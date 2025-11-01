import "./ChatBubble.css";

// 말풍선
const ChatBubble = ({
  message,
  isMine = false,
  name,
  avatarUrl,
  onImageClick,
}) => {
  const isSystem = message?.message_type === 'SYSTEM';
  const formatTime = (iso) => {
    if (!iso) return "";
    const d = new Date(iso);
    if (isNaN(d)) return "";
    const hh = String(d.getHours()).padStart(2, "0");
    const mm = String(d.getMinutes()).padStart(2, "0");
    return `${hh}:${mm}`;
  };

  if (isSystem) {
    return (
      <div className="bubble bubble--system">
        <div className="bubble__system">
          {message?.content || ''}
        </div>
      </div>
    );
  }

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
        <div style={{ display: "flex", alignItems: "flex-end", gap: 6 }}>
          {isMine && (
            <div className="bubble__time">
              {formatTime(message?.created_at)}
            </div>
          )}
          <div className="bubble__body">
            {message?.message_type === "IMAGE" ? (
              <img
                src={message?.file_url || message?.content}
                alt="image"
                onClick={() => onImageClick && onImageClick(message)}
                style={{
                  cursor: onImageClick ? "zoom-in" : "default",
                  maxWidth: 240,
                  maxHeight: 240,
                  borderRadius: 8,
                  objectFit: "cover",
                }}
              />
            ) : (
              message?.content
            )}
          </div>
          {!isMine && (
            <div className="bubble__time">
              {formatTime(message?.created_at)}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ChatBubble;
