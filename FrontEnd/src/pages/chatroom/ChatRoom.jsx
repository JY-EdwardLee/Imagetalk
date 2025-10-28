import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import useDrawingStore from '../../store/drawingStore';
import { io } from 'socket.io-client';
import ChatBubble from './ChatBubble';
import ChatField from './ChatField';
import ChatSidePanel from './ChatSidePanel';
import './ChatRoom.css';

const SOCKET_URL = import.meta.env.VITE_SOCKET_URL || 'http://localhost:3000';
// Use a shared empty array to keep selector snapshots stable
const EMPTY_MESSAGES = [];

const ChatRoom = () => {
   const { projectId } = useParams();
   const location = useLocation();
   const navigate = useNavigate();
   const pid = Number(projectId);
   const headerTitle = location.state?.title || (pid ? `프로젝트 #${pid}` : '');
   const messages = useChatStore(s => {
      const key = pid ? String(pid) : null;
      return key && s.messages[key] ? s.messages[key] : EMPTY_MESSAGES;
   });
   const chat = useChatStore(s => s.chats.find(c => c.id === pid));
   const [input, setInput] = useState('');
   const [menuOpen, setMenuOpen] = useState(false);
   const [selectedImage, setSelectedImage] = useState(null);
   const socketRef = useRef(null);
   const myUserId = useMemo(() => 1, []);
   const participants = useMemo(() => {
      if (chat?.type === 'dm') {
         return [
            { id: myUserId, name: '김싸피', isOwner: true, avatarUrl: '' },
            { id: 2, name: headerTitle, isOwner: false, avatarUrl: '' },
         ];
      }
      return [
         { id: 1, name: '김싸피', isOwner: true, avatarUrl: '' },
         { id: 2, name: '이작가', isOwner: false, avatarUrl: '' },
         { id: 3, name: '박작가', isOwner: false, avatarUrl: '' },
      ];
   }, [chat?.type, headerTitle, myUserId]);

   const formatDateKey = iso => {
      const d = new Date(iso || Date.now());
      if (isNaN(d)) return 'unknown';
      const y = d.getFullYear();
      const m = String(d.getMonth() + 1).padStart(2, '0');
      const da = String(d.getDate()).padStart(2, '0');
      return `${y}-${m}-${da}`;
   };

   const formatDateLabel = iso => {
      const d = new Date(iso || Date.now());
      if (isNaN(d)) return '';
      const today = new Date();
      const ymd = x => `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
      const todayKey = ymd(today);
      const yesterday = new Date(today);
      yesterday.setDate(today.getDate() - 1);
      const yKey = ymd(yesterday);
      const key = ymd(d);
      if (key === todayKey) return '오늘';
      if (key === yKey) return '어제';
      const mm = String(d.getMonth() + 1).padStart(2, '0');
      const dd = String(d.getDate()).padStart(2, '0');
      return `${d.getFullYear()}.${mm}.${dd}`;
   };

   const renderItems = useMemo(() => {
      const items = [];
      let lastDay = null;
      for (const m of messages) {
         const baseTs = m?.created_at || m?.updated_at || null;
         const dayKey = formatDateKey(baseTs);
         if (dayKey !== lastDay) {
            items.push({
               type: 'sep',
               key: `sep-${dayKey}`,
               label: formatDateLabel(baseTs),
            });
            lastDay = dayKey;
         }
         items.push({
            type: 'msg',
            key: `msg-${m.message_id}`,
            msg: m,
         });
      }
      return items;
   }, [messages]);

   // ensure message array once per pid
   useEffect(() => {
      if (!pid) return;
      useChatStore.getState().ensureMessages(pid);
   }, [pid]);

   // socket lifecycle effect (depend only on pid)
   useEffect(() => {
      if (!pid) return;

      const socket = io(SOCKET_URL, {
         transports: ['websocket'],
         withCredentials: true,
      });
      socketRef.current = socket;

      socket.on('connect', () => {
         socket.emit('room:join', { project_id: pid });
      });

      socket.on('message:new', msg => {
         useChatStore.getState().addMessage(pid, msg);
      });

      return () => {
         if (socket && socket.connected) {
            socket.emit('room:leave', { project_id: pid });
         }
         socket.disconnect();
         socketRef.current = null;
      };
   }, [pid]);

   const handleSend = () => {
      const content = input.trim();
      if (!content || !socketRef.current) return;

      const payload = {
         message_id: Date.now(),
         project_id: pid,
         sender_id: myUserId,
         content,
         message_type: 'TEXT',
         reply_to: null,
         is_deleted: false,
         is_updated: false,
         created_at: new Date().toISOString(),
         updated_at: new Date().toISOString(),
      };

      socketRef.current.emit('message:send', payload);
      useChatStore.getState().addMessage(pid, payload);
      setInput('');
   };

   const handleSendImage = dataUrl => {
      if (!dataUrl || !socketRef.current) return;
      const payload = {
         message_id: Date.now(),
         project_id: pid,
         sender_id: myUserId,
         content: dataUrl,
         message_type: 'IMAGE',
         reply_to: null,
         is_deleted: false,
         is_updated: false,
         created_at: new Date().toISOString(),
         updated_at: new Date().toISOString(),
      };
      socketRef.current.emit('message:send', payload);
      useChatStore.getState().addMessage(pid, payload);
   };

   const openImage = msg => {
      const imageSrc = msg?.file_url || msg?.content || null;
      if (!imageSrc) return;

      // drawingStore에 이미지 URL 저장
      useDrawingStore.getState().setCanvasImageUrl(imageSrc);

      // KonvaTest 페이지로 이동
      navigate('/canvas');
   };
   const closeImage = () => setSelectedImage(null);

   if (!pid) {
      return (
         <div className="chatroom" style={{ padding: 16 }}>
            잘못된 채팅방입니다. 채팅 목록에서 방을 선택해 주세요.
         </div>
      );
   }

   return (
      <div className="chatroom">
         <div className="chatroom__header">
            <Link to="/chatlist" aria-label="back" className="chatroom__back">
               ←
            </Link>
            <div className="chatroom__title">{headerTitle}</div>
            <button aria-label="menu" onClick={() => setMenuOpen(v => !v)} className="chatroom__menu">
               ≡
            </button>
            <ChatSidePanel
               open={menuOpen}
               title={headerTitle}
               myUserId={myUserId}
               participants={participants}
               onClose={() => setMenuOpen(false)}
               projectId={Number(projectId)}
            />
         </div>

         <div className="chatroom__body">
            {renderItems.map(it =>
               it.type === 'sep' ? (
                  <div key={it.key} className="chatroom__date-sep">
                     <span className="chatroom__date-sep-label">{it.label}</span>
                  </div>
               ) : (
                  <ChatBubble
                     key={it.key}
                     message={it.msg}
                     isMine={it.msg.sender_id === myUserId}
                     name={it.msg.sender_name}
                     avatarUrl={it.msg.sender_avatar}
                     onImageClick={openImage}
                  />
               ),
            )}
         </div>

         <div className="chatroom__field">
            <ChatField
               value={input}
               onChange={setInput}
               onSend={handleSend}
               onSendImage={handleSendImage}
               placeholder="메시지 입력"
            />
         </div>

         {selectedImage && (
            <div
               onClick={closeImage}
               style={{
                  position: 'fixed',
                  inset: 0,
                  background: 'rgba(0,0,0,0.8)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  zIndex: 1000,
                  cursor: 'zoom-out',
               }}>
               <img
                  src={selectedImage}
                  alt="preview"
                  style={{
                     maxWidth: '90vw',
                     maxHeight: '90vh',
                     borderRadius: 8,
                     boxShadow: '0 8px 24px rgba(0,0,0,0.6)',
                  }}
                  onClick={e => e.stopPropagation()}
               />
            </div>
         )}
      </div>
   );
};

export default ChatRoom;
