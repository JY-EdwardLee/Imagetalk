import { useState } from 'react';
import './ChatField.css';
import IconAttach from '../../assets/image.png';
import IconSend from '../../assets/send.png';

// 채팅 보내는 필드
const ChatField = ({
   value = '',
   onChange = () => {},
   onSend = () => {},
   onSendImage = () => {},
   placeholder = '메시지를 입력하세요.',
}) => {
   const [isComposing, setIsComposing] = useState(false);

   const handleKeyDown = e => {
      // IME(한글 등) 입력 중에는 Enter를 전송 트리거로 처리하지 않음
      const composing = isComposing || e.isComposing || e.nativeEvent?.isComposing;
      if (e.key === 'Enter' && !e.shiftKey && !composing) {
         e.preventDefault();
         onSend();
      }
   };

   const handlePickImage = () => {
      const input = document.createElement('input');
      input.type = 'file';
      input.accept = 'image/*';
      input.onchange = e => {
         const file = e.target.files && e.target.files[0];
         if (!file) return;
         const reader = new FileReader();
         reader.onload = () => {
            const dataUrl = reader.result;
            if (typeof dataUrl !== 'string') return;
            // 원본 이미지를 그대로 전송
            onSendImage(dataUrl, file);
         };
         reader.readAsDataURL(file);
      };
      input.click();
   };

   return (
      <div className="chatfield">
         <input
            value={value}
            onChange={e => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            onCompositionStart={() => setIsComposing(true)}
            onCompositionEnd={() => setIsComposing(false)}
            placeholder={placeholder}
            className="chatfield__input"
         />
         <button onClick={handlePickImage} className="chatfield__btn chatfield__btn--icon" title="이미지 첨부" aria-label="이미지 첨부" style={{ marginRight: 0 }}>
           <img src={IconAttach} alt="첨부" width={20} height={20} />
        </button>
        <button onClick={onSend} className="chatfield__btn chatfield__btn--icon" title="메시지 보내기" aria-label="메시지 보내기">
           <img src={IconSend} alt="전송" width={20} height={20} />
        </button>
      </div>
   );
};

export default ChatField;
