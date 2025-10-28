import { useState } from "react";
import "./ChatField.css";

// 채팅 보내는 필드
const ChatField = ({
  value = "",
  onChange = () => {},
  onSend = () => {},
  onSendImage = () => {},
  placeholder = "메시지 입력",
}) => {
  const [isComposing, setIsComposing] = useState(false);

  const handleKeyDown = (e) => {
    // IME(한글 등) 입력 중에는 Enter를 전송 트리거로 처리하지 않음
    const composing =
      isComposing || e.isComposing || e.nativeEvent?.isComposing;
    if (e.key === "Enter" && !e.shiftKey && !composing) {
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
        if (typeof dataUrl !== "string") return;
        // Compress via canvas
        const img = new Image();
        img.onload = () => {
          try {
            const maxW = 1280;
            const maxH = 1280;
            let { width, height } = img;
            if (width > maxW || height > maxH) {
              const ratio = Math.min(maxW / width, maxH / height);
              width = Math.round(width * ratio);
              height = Math.round(height * ratio);
            }
            const canvas = document.createElement("canvas");
            canvas.width = width;
            canvas.height = height;
            const ctx = canvas.getContext("2d");
            ctx.drawImage(img, 0, 0, width, height);
            const compressed = canvas.toDataURL("image/jpeg", 0.82);
            onSendImage(compressed || dataUrl, file);
          } catch {
            onSendImage(dataUrl, file);
          }
        };
        img.onerror = () => onSendImage(dataUrl, file);
        img.src = dataUrl;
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
        onCompositionStart={() => setIsComposing(true)}
        onCompositionEnd={() => setIsComposing(false)}
        placeholder={placeholder}
        className="chatfield__input"
      />
      <button
        onClick={handlePickImage}
        className="chatfield__btn"
        style={{ marginRight: 8 }}
      >
        이미지
      </button>
      <button onClick={onSend} className="chatfield__btn">
        전송
      </button>
    </div>
  );
};

export default ChatField;
