import "./ChatField.css";

// 채팅 보내는 필드
const ChatField = ({
  value = "",
  onChange = () => {},
  onSend = () => {},
  onSendImage = () => {},
  placeholder = "메시지 입력",
}) => {
  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  const handlePickImage = () => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.onchange = (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        const dataUrl = reader.result;
        if (typeof dataUrl === "string") {
          onSendImage(dataUrl, file);
        }
      };
      reader.readAsDataURL(file);
    };
    input.click();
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
      <button onClick={handlePickImage} className="chatfield__btn" style={{ marginRight: 8 }}>
        이미지
      </button>
      <button onClick={onSend} className="chatfield__btn">
        전송
      </button>
    </div>
  );
};

export default ChatField;
