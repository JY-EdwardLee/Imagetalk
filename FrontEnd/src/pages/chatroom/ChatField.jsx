import "./ChatField.css";

// 채팅 보내는 필드
const ChatField = ({
  value = "",
  onChange = () => {},
  onSend = () => {},
  placeholder = "메시지 입력",
}) => {
  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  return (
    <div className="chatfield">
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        className="chatfield__input"
      />
      <button onClick={onSend} className="chatfield__btn">
        전송
      </button>
    </div>
  );
};

export default ChatField;
