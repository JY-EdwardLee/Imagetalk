import './ChatBubble.css';
import IconAI from '../../assets/ai_bot.png';
// AI 모달용 말풍선 (선택 기능 추가)
const ChatBubbleAI = ({
   message,
   isMine = false,
   name,
   avatarUrl,
   onImageClick,
   isSelected = false,
   onSelect = () => {},
}) => {
   const isSystem = message?.message_type === 'SYSTEM';
   const hasAiBadge = message?.is_schedule;
   const formatTime = iso => {
      if (!iso) return '';
      const d = new Date(iso);
      if (isNaN(d)) return '';
      const hh = String(d.getHours()).padStart(2, '0');
      const mm = String(d.getMinutes()).padStart(2, '0');
      return `${hh}:${mm}`;
   };

   // 디버깅: 시스템 메시지 확인 또는 이미지 메시지 필터링
   if (isSystem || message?.message_type === 'IMAGE') {
      return null;
   }

   return (
      <div
         className={`bubble ${isMine ? 'bubble--right' : 'bubble--left'} ${isSelected ? 'bubble--selected' : ''}`}
         onClick={() => onSelect(message.message_id)}
         style={{ cursor: 'pointer' }}>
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
               {isMine && (
                  <div className="bubble__time-wrap">
                     {hasAiBadge && (
                        <div className="bubble__ai-badge">
                           <img src={IconAI} alt="AI 추천" />
                           <span>AI 추천</span>
                        </div>
                     )}
                     <div className="bubble__time">{formatTime(message?.created_at)}</div>
                  </div>
               )}
               {message?.message_type === 'IMAGE' ? (
                  <img
                     className="bubble__image"
                     src={message?.file_url || message?.content}
                     alt="image"
                     onClick={e => {
                        e.stopPropagation();
                        onImageClick && onImageClick(message);
                     }}
                     style={{ cursor: onImageClick ? 'zoom-in' : 'default' }}
                  />
               ) : (
                  <div className="bubble__body">{message?.content}</div>
               )}
               {!isMine && (
                  <div className="bubble__time-wrap">
                     <div className="bubble__time">{formatTime(message?.created_at)}</div>
                     {hasAiBadge && (
                        <div className="bubble__ai-badge">
                           <img src={IconAI} alt="AI 추천" />
                           <span>AI 추천</span>
                        </div>
                     )}
                  </div>
               )}
            </div>
         </div>
      </div>
   );
};

export default ChatBubbleAI;
