import './ChatBubble.css';

// 말풍선
const ChatBubble = ({ message, isMine = false, name, avatarUrl, onImageClick }) => {
   const isSystem = message?.message_type === 'SYSTEM';
   const formatTime = iso => {
      if (!iso) return '';
      // 타임존 정보가 없는 문자열은 UTC 기준이라고 가정
      const hasTimezoneInfo = /[zZ]|[+-]\d{2}:?\d{2}$/.test(iso);
      const dateString = hasTimezoneInfo ? iso : `${iso}Z`;
      const d = new Date(dateString);
      if (isNaN(d)) return '';
      return d.toLocaleTimeString([], {
         hour: '2-digit',
         minute: '2-digit',
      });
   };

   // 디버깅: 시스템 메시지 확인
   if (isSystem) {
      console.log('[ChatBubble] Rendering system message:', message);
      return (
         <div className="bubble bubble--system">
            <div className="bubble__system">{message?.content || ''}</div>
         </div>
      );
   }

   return (
      <div className={`bubble ${isMine ? 'bubble--right' : 'bubble--left'}`}>
         {!isMine && (
            <div className="bubble__avatar">
               {avatarUrl ? (
                  <img
                     src={avatarUrl}
                     alt={name || 'avatar'}
                     style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                  />
               ) : (
                  <span style={{ fontSize: 12, color: '#444' }}>{name ? name[0] : 'U'}</span>
               )}
            </div>
         )}
         <div
            style={{
               display: 'flex',
               flexDirection: 'column',
               alignItems: isMine ? 'flex-end' : 'flex-start',
            }}>
            {!isMine && name && <div className="bubble__meta">{name}</div>}
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: 6 }}>
               {isMine && <div className="bubble__time">{formatTime(message?.created_at)}</div>}
               {message?.message_type === 'IMAGE' ? (
                  <img
                     className="bubble__image"
                     src={message?.file_url || message?.content}
                     alt="image"
                     onClick={() => onImageClick && onImageClick(message)}
                     style={{ cursor: onImageClick ? 'zoom-in' : 'default' }}
                  />
               ) : (
                  <div className="bubble__body">
                     {message?.translatedText &&
                     !message.translatedText.includes('[번역') &&
                     !message.translatedText.includes('[번역 오류]') &&
                     !message.translatedText.includes('[번역 실패]') &&
                     message.translatedText.trim() !== '' &&
                     message.translatedText.trim() !== message?.content?.trim() ? (
                        <>
                           <div>{message.translatedText}</div>
                           <div
                              style={{
                                 fontSize: '0.85em',
                                 color: '#000',
                                 fontWeight: 'bold',
                                 marginTop: 2,
                              }}>
                              ({message?.content})
                           </div>
                        </>
                     ) : (
                        <div>{message?.content}</div>
                     )}
                  </div>
               )}
               {!isMine && <div className="bubble__time">{formatTime(message?.created_at)}</div>}
            </div>
         </div>
      </div>
   );
};

export default ChatBubble;
