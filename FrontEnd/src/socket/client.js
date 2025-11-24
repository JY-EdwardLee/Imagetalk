import { io } from 'socket.io-client';
import { useChatStore } from '../store/chatStore';
import { useUserStore } from '../store/userStore';
import { useNotificationStore } from '../store/notificationStore';

let socket = null;
let initialized = false;

const RAW_BASE =
   import.meta.env.VITE_SOCKET_URL ||
   import.meta.env.VITE_API_BASE_URL ||
   (typeof window !== 'undefined' ? window.location.origin : '');
const SOCKET_URL = String(RAW_BASE || '').replace(/\/?api\/?$/i, '');

export function initSocket(params = {}) {
   // eslint-disable-next-line no-unused-vars
   const { user_id, name } = params;
   if (initialized && socket?.connected) return socket;
   if (!socket) {
      socket = io(SOCKET_URL, {
         path: '/socket.io',
         withCredentials: true,
         transports: ['websocket', 'polling'], // polling 제거, websocket만 사용
         reconnectionAttempts: 15, // 재연결 시도 횟수 추가 증가
         timeout: 45000, // 타임아웃 45초로 증가
         maxHttpBufferSize: 1e8, // 100MB 버퍼 크기
         reconnectionDelay: 1000, // 재연결 대기 시간 감소 (빠른 재연결)
         reconnectionDelayMax: 8000, // 최대 재연결 대기 시간
         forceNew: false, // 기존 연결 유지
         forceJSONP: false, // JSONP 비활성화
         rememberUpgrade: true, // 업그레이드 기억
         upgrade: true, // 업그레이드 허용
         pingInterval: 25000, // 25초마다 핑 전송
         pingTimeout: 60000, // 60초 핑 타임아웃
      });
   }
   if (initialized) return socket;

   // Core listeners
   socket.on('connect', () => {
      console.log('✅ Socket connected:', socket.id);
      try {
         const fetchNotifications = useNotificationStore.getState().fetchNotifications;
         const me = useUserStore.getState().me;
         if (me?.user_id) {
            void fetchNotifications();
         }
      } catch (error) {
         console.warn('[socket] 알림 초기 fetch 실패', error);
      }
   });

   socket.on('disconnect', reason => {
      console.warn('❌ Socket disconnected:', reason);

      // transport close: 네트워크 연결 끊김 (가장 흔한 경우)
      if (reason === 'transport close') {
         console.log('🔄 Network disconnected, attempting immediate reconnect...');
         // 즉시 재연결 시도
         setTimeout(() => {
            if (socket && !socket.connected) {
               socket.connect();
            }
         }, 500);
      }
      // io server disconnect: 서버가 강제로 연결을 끊은 경우
      else if (reason === 'io server disconnect') {
         console.log('🔄 Server forced disconnect, reconnecting...');
         socket.connect();
      }
      // ping timeout: 핑 타임아웃
      else if (reason === 'ping timeout') {
         console.log('🔄 Ping timeout, reconnecting...');
         socket.connect();
      }
   });

   socket.on('connect_error', error => {
      console.error('❌ Socket connection error:', error);
   });

   socket.on('reconnect', attemptNumber => {
      console.log('🔄 Socket reconnected after', attemptNumber, 'attempts');
   });

   socket.on('reconnect_failed', () => {
      console.error('❌ Socket reconnection failed');
   });

   // Presence event handler function
   const handlePresenceEvent = (type, payload) => {
      console.log(`[Socket] ${type} event received:`, payload); // 디버깅 로그

      const room = payload.room || payload.room_id;
      if (!room) {
         console.warn(`[Socket] No room in ${type} event:`, payload);
         return;
      }

      const isDM = typeof room === 'string' && String(room).startsWith('direct_');
      const st = useChatStore.getState();
      const chatId = isDM ? String(room) : Number(room);

      // 닉네임 조회 (payload에 있으면 사용, 없으면 참여자 목록에서 찾기)
      let userName = payload.nickname || payload.user_name || payload.name;
      if (!userName && payload.user_id) {
         const chat = st.chats.find(c => c.id === chatId);
         const participant = chat?.participants?.find(p => p.user_id === payload.user_id);
         userName = participant?.nickname || participant?.name;
      }

      console.log(`[Socket] ${type} - userName:`, userName, `chatId:`, chatId); // 디버깅

      // user_left 이벤트 시 참여자 목록에서 제거
      if (type === 'user_left' && payload.user_id) {
         st.removeParticipant(chatId, payload.user_id);
      }

      // 시스템 메시지 생성 (퇴장 문구를 요구사항에 맞게 조정)
      const defaultMsg =
         type === 'user_joined'
            ? `${userName || '사용자'}님이 입장했습니다.`
            : `${userName || '사용자'}님이 나가셨습니다.`;

      const sysMsg = {
         message_id: Date.now(),
         project_id: chatId,
         sender_id: null,
         content: payload.message || defaultMsg,
         message_type: 'SYSTEM',
         canvas_id: null,
         created_at: payload.timestamp,
         updated_at: payload.timestamp,
      };

      console.log(`[Socket] Adding system message:`, sysMsg); // 디버깅

      // DM 방에는 퇴장 시스템 메시지를 표시하지 않음 (요구사항)
      if (type === 'user_left' && isDM) {
         return;
      }

      if (isDM) {
         st.ensureMessages(String(room));
         st.addMessage(String(room), sysMsg);
         console.log(`[Socket] Messages after adding:`, st.messages[String(room)]?.slice(-3)); // 최근 3개 메시지
      } else {
         const pid = Number(room);
         st.ensureMessages(pid);
         st.addMessage(pid, sysMsg);
         console.log(`[Socket] Messages after adding:`, st.messages[pid]?.slice(-3)); // 최근 3개 메시지
      }
   };

   // Legacy/project payload
   socket.on('chat_message', data => {
      if (!data) return;
      const pid = Number(data?.room_id);
      if (!pid) return;
      const mid = data?.message_id ?? Date.now();
      const normalized = {
         message_id: mid,
         project_id: pid,
         sender_id: data.user_id,
         content: data.content,
         message_type: data.message_type,
         canvas_id: data.canvas_id ?? null,
         file_url: data.message_type === 'IMAGE' ? data.file_url || data.content : undefined,
         created_at: data.timestamp,
         updated_at: data.timestamp,
      };
      const st = useChatStore.getState();
      st.ensureMessages(pid);
      st.addMessage(pid, normalized);
   });

   // 사용자 입장/퇴장 이벤트
   socket.on('user_joined', data => {
      console.log('[Socket] user_joined event:', data);
      handlePresenceEvent('user_joined', data);
   });

   socket.on('user_left', data => {
      console.log('[Socket] user_left event:', data);
      handlePresenceEvent('user_left', data);
   });

   // Canvas 관련 웹소켓 이벤트 (백엔드와 동기화)
   socket.on('canvas_update', data => {
      console.log('🎨 캔버스 업데이트 수신:', data);
      // 캔버스 컴포넌트에서 처리할 이벤트
   });

   socket.on('canvas_draw', data => {
      console.log('✏️ 캔버스 그리기 수신:', data);
      // 실시간 그리기 데이터 처리
   });

   socket.on('layer_update', data => {
      console.log('📚 레이어 업데이트 수신:', data);
      // 레이어 표시/숨김 등 처리
   });

   socket.on('object_created', data => {
      console.log('🔷 객체 생성 수신:', data);
      // 새로운 객체 추가 처리
   });

   socket.on('object_updated', data => {
      console.log('🔷 객체 수정 수신:', data);
      // 객체 수정 처리
   });

   socket.on('object_deleted', data => {
      console.log('🗑️ 객체 삭제 수신:', data);
      // 객체 삭제 처리
   });

   socket.on('canvas_erase', data => {
      console.log('🗑️ 캔버스 지우기 수신:', data);
      // 캔버스 지우기 데이터 처리
   });

   // 말풍선(쓰레드와 댓글) 관련 웹소켓 이벤트
   socket.on('canvas_comment_create', data => {
      console.log('💬 말풍선 생성 수신:', data);
      // 말풍선 생성 처리 (첫 댓글 포함)
   });

   socket.on('canvas_comment_add', data => {
      console.log('💬 댓글 추가 수신:', data);
      // 기존 말풍선에 댓글 추가 처리
   });

   socket.on('canvas_comment_delete', data => {
      console.log('🗑️ 말풍선 삭제 수신:', data);
      // 말풍선 삭제 처리
   });

   socket.on('canvas_comment_thread_delete', data => {
      console.log('🗑️ 댓글 삭제 수신:', data);
      // 말풍선 내 특정 댓글 삭제 처리
   });

   socket.on('notification', (payload = {}) => {
      try {
         useNotificationStore.getState().addNotification(payload);
         console.log('📬 알림 수신:', payload);
      } catch (error) {
         console.error('❌ 알림 처리 실패:', error);
      }
   });

   // Unified typed payloads (DM 포함)
   socket.on('message', payload => {
      try {
         if (!payload || typeof payload !== 'object') return;
         const type = payload.type;
         if (type === 'connection_established' || type === 'image_processing') return;
         if (type === 'error') {
            console.error('[socket error]', payload.message);
            return;
         }
         // DM join ack: ensure DM chat exists with server-provided room string
         if (type === 'joined_direct_chat') {
            const room = payload.room || payload.room_id;
            if (!room) return;
            const isDM = typeof room === 'string' && String(room).startsWith('direct_');
            if (!isDM) return;
            const st = useChatStore.getState();
            const me = useUserStore.getState().me;
            const myId = Number(me?.user_id);
            const otherId = Number(payload.friend_id);
            const profiles = useUserStore.getState().profiles;
            const friends = useUserStore.getState().friends;
            const resolve = uid => profiles?.[uid] || friends?.find?.(f => Number(f.user_id) === uid) || {};
            const mePart = me
               ? {
                    user_id: myId,
                    id: myId,
                    name: me.name,
                    nickname: me.nickname,
                    profile_image: me.profile_image,
                 }
               : { user_id: myId, id: myId };
            const otherP = resolve(otherId);
            const otherPart = {
               user_id: otherId,
               id: otherId,
               name: otherP?.name,
               nickname: otherP?.nickname ?? otherP?.name,
               profile_image: otherP?.profile_image ?? otherP?.avatarUrl ?? '',
            };
            const participants = [mePart, otherPart].filter(Boolean);
            const name = otherPart.nickname || otherPart.name || `DM ${otherId}`;
            const dmId = String(room);
            const ensured = st.ensureDMChat(name, dmId, participants);
            if (ensured?.id) {
               useChatStore.getState().setChatParticipants?.(ensured.id, participants);
            }
            st.ensureMessages(dmId);
            return;
         }

         if (type !== 'message') return;

         const room = payload.room || payload.room_id;
         const isDM = typeof room === 'string' && String(room).startsWith('direct_');
         const st = useChatStore.getState();

         const normalized = {
            message_id: payload?.message_id ?? Date.now(),
            project_id: isDM ? String(room) : Number(room),
            sender_id: payload.user_id,
            content: payload.content,
            message_type: payload.message_type,
            canvas_id: payload.canvas_id ?? null,
            file_url: payload.message_type === 'IMAGE' ? payload.file_url || payload.content : undefined,
            created_at: payload.timestamp,
            updated_at: payload.timestamp,
         };

         if (isDM) {
            // Ensure DM chat exists with participants
            const me = useUserStore.getState().me;
            const myId = Number(me?.user_id);
            const otherId = Number(payload.user_id) === myId ? Number(payload.receiver_id) : Number(payload.user_id);
            const profiles = useUserStore.getState().profiles;
            const friends = useUserStore.getState().friends;
            const resolve = uid => profiles?.[uid] || friends?.find?.(f => Number(f.user_id) === uid) || {};
            const mePart = me
               ? {
                    user_id: myId,
                    id: myId,
                    name: me.name,
                    nickname: me.nickname,
                    profile_image: me.profile_image,
                 }
               : { user_id: myId, id: myId };
            const otherP = resolve(otherId);
            const otherPart = {
               user_id: otherId,
               id: otherId,
               name: otherP?.name,
               nickname: otherP?.nickname ?? otherP?.name,
               profile_image: otherP?.profile_image ?? otherP?.avatarUrl ?? '',
            };
            const participants = [mePart, otherPart].filter(Boolean);
            const name = otherPart.nickname || otherPart.name || `DM ${otherId}`;
            const dmId = String(room);
            const ensure = st.ensureDMChat(name, dmId, participants);
            if (ensure?.id) {
               useChatStore.getState().setChatParticipants?.(ensure.id, participants);
            }
            st.ensureMessages(dmId);
            st.addMessage(dmId, normalized);
         } else {
            const pid = Number(room);
            st.ensureMessages(pid);
            st.addMessage(pid, normalized);
         }
      } catch (e) {
         console.error('[message handler error]', e);
      }
   });

   socket.on('image_error', err => console.error('Image error:', err?.message || err));
   socket.on('error', err => console.error('[socket error]', err));

   initialized = true;
   return socket;
}

// Canvas 관련 웹소켓 발신 함수 (백엔드와 동기화)
export function emitCanvasDraw(room, canvasData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas draw');
      return;
   }
   socket.emit('canvas_draw', {
      room,
      canvas_data: canvasData,
   });
}

export function emitLayerUpdate(room, layerData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for layer update');
      return;
   }
   socket.emit('layer_update', {
      room,
      layer_data: layerData,
   });
}

export function emitObjectCreate(room, objectData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for object create');
      return;
   }
   socket.emit('object_create', {
      room,
      object_data: objectData,
   });
}

export function emitObjectUpdate(room, objectId, objectData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for object update');
      return;
   }
   socket.emit('object_update', {
      room,
      object_id: objectId,
      object_data: objectData,
   });
}

export function emitObjectDelete(room, objectId) {
   if (!socket?.connected) {
      console.warn('Socket not connected for object delete');
      return;
   }
   socket.emit('object_delete', {
      room,
      object_id: objectId,
   });
}

export function emitCanvasErase(room, eraseData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas erase');
      return;
   }
   socket.emit('canvas_erase', {
      room,
      erase_data: eraseData,
   });
}

// 말풍선(쓰레드와 댓글) 관련 웹소켓 발신 함수
export function emitCanvasCommentCreate(room, commentData, ack) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas comment create');
      return;
   }
   socket.emit(
      'canvas_comment_create',
      {
         room,
         comment_data: commentData,
      },
      typeof ack === 'function' ? ack : undefined,
   );
}

export function emitCanvasCommentAdd(room, threadData, ack) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas comment add');
      return;
   }
   socket.emit(
      'canvas_comment_add',
      {
         room,
         thread_data: threadData,
      },
      typeof ack === 'function' ? ack : undefined,
   );
}

export function emitCanvasCommentDelete(room, commentData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas comment delete');
      return;
   }
   socket.emit('canvas_comment_delete', {
      room,
      delete_data: commentData,
   });
}

export function emitCanvasCommentThreadDelete(room, threadData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas comment thread delete');
      return;
   }
   socket.emit('canvas_comment_thread_delete', {
      room,
      delete_data: threadData,
   });
}

export function emitCanvasCommentThreadUpdate(room, threadData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas comment thread update');
      return;
   }
   socket.emit('canvas_comment_thread_update', {
      room,
      update_data: threadData,
   });
}

export function getSocket() {
   return socket;
}

// 캔버스 객체 이동
export function emitCanvasObjectMove(room, moveData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas object move');
      return;
   }
   socket.emit('canvas_object_move', {
      room,
      move_data: moveData,
   });
}

// 캔버스 말풍선 이동
export function emitCanvasCommentMove(room, moveData) {
   if (!socket?.connected) {
      console.warn('Socket not connected for canvas comment move');
      return;
   }
   socket.emit('canvas_comment_move', {
      room,
      move_data: moveData,
   });
}
