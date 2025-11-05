import { io } from 'socket.io-client';
import { useChatStore } from '../store/chatStore';
import { useUserStore } from '../store/userStore';

let socket = null;
let initialized = false;

const RAW_BASE = import.meta.env.VITE_SOCKET_URL || import.meta.env.VITE_API_BASE_URL || (typeof window !== 'undefined' ? window.location.origin : '');
const SOCKET_URL = String(RAW_BASE || '').replace(/\/?api\/?$/i, '');

export function initSocket({ user_id, name }) {
  if (initialized && socket?.connected) return socket;
  if (!socket) {
    socket = io(SOCKET_URL, {
      path: '/socket.io',
      withCredentials: false,
      transports: ['websocket', 'polling'],
      reconnectionAttempts: 5,
      timeout: 10000,
    });
  }
  if (initialized) return socket;

  // Core listeners
  socket.on('connect', () => {
    // no-op: joining specific rooms is done by pages (e.g., ChatRoom) if needed
  });

  // Legacy/project payload
  socket.on('chat_message', (data) => {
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
      file_url: data.message_type === 'IMAGE' ? (data.file_url || data.content) : undefined,
      created_at: data.timestamp,
      updated_at: data.timestamp,
    };
    const st = useChatStore.getState();
    st.ensureMessages(pid);
    st.addMessage(pid, normalized);
  });

  // Unified typed payloads (DM 포함)
  socket.on('message', (payload) => {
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
        const resolve = (uid) => profiles?.[uid] || friends?.find?.((f) => Number(f.user_id) === uid) || {};
        const mePart = me ? { user_id: myId, id: myId, name: me.name, nickname: me.nickname, profile_image: me.profile_image } : { user_id: myId, id: myId };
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

      // Presence events: user_joined/user_left → append as SYSTEM message
      if (type === 'user_joined' || type === 'user_left') {
        const room = payload.room || payload.room_id;
        if (!room) return;
        const isDM = typeof room === 'string' && String(room).startsWith('direct_');
        const st = useChatStore.getState();
        const sysMsg = {
          message_id: Date.now(),
          project_id: isDM ? String(room) : Number(room),
          sender_id: null,
          content: payload.message || (type === 'user_joined' ? '사용자가 입장했습니다.' : '사용자가 퇴장했습니다.'),
          message_type: 'SYSTEM',
          canvas_id: null,
          created_at: payload.timestamp,
          updated_at: payload.timestamp,
        };
        if (isDM) {
          st.ensureMessages(String(room));
          st.addMessage(String(room), sysMsg);
        } else {
          const pid = Number(room);
          st.ensureMessages(pid);
          st.addMessage(pid, sysMsg);
        }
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
        file_url: payload.message_type === 'IMAGE' ? (payload.file_url || payload.content) : undefined,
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
        const resolve = (uid) => profiles?.[uid] || friends?.find?.((f) => Number(f.user_id) === uid) || {};
        const mePart = me ? { user_id: myId, id: myId, name: me.name, nickname: me.nickname, profile_image: me.profile_image } : { user_id: myId, id: myId };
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

  socket.on('image_error', (err) => console.error('Image error:', err?.message || err));
  socket.on('error', (err) => console.error('[socket error]', err));

  initialized = true;
  return socket;
}

export function getSocket() {
  return socket;
}
