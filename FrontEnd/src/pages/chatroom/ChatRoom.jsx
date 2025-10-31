import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import useDrawingStore from "../../store/drawingStore";
import ChatBubble from "./ChatBubble";
import ChatField from "./ChatField";
import ChatSidePanel from "./ChatSidePanel";
import "./ChatRoom.css";
import { useUserStore } from "../../store/userStore";
import { io } from "socket.io-client";
import { getAuthHeaders } from "../../apis/Baseapi";

const SOCKET_URL = 'https://dev.ssafy-playcon.co.kr/';
const API_URL = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || SOCKET_URL;

const withSlash = (s) => (s?.endsWith('/') ? s : `${s}/`);

const EMPTY_MESSAGES = [];

const ChatRoom = () => {
  const { projectId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const pid = Number(projectId);
  const headerTitle = location.state?.title || (pid ? `프로젝트 #${pid}` : "");
  const messages = useChatStore((s) => {
    const key = pid ? String(pid) : null;
    return key && s.messages[key] ? s.messages[key] : EMPTY_MESSAGES;
  });
  const storageImages = useChatStore((s) => s.storageImages);
  const chat = useChatStore((s) => s.chats.find((c) => c.id === pid));
  const [input, setInput] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [selectedImage, setSelectedImage] = useState(null);
  const socketRef = useRef(null);
  const me = useUserStore((s) => s.me);
  const profiles = useUserStore((s) => s.profiles);
  const friends = useUserStore((s) => s.friends);
  const myUserId = useMemo(() => me?.user_id ?? 1, [me?.user_id]);

  const getApiUrl = (project_id) => {
    return `${withSlash(API_URL)}chat/projects/${project_id}/messages`;
  };

  const getMembersUrl = (project_id) => {
    return `${withSlash(API_URL)}chat/projects/${project_id}/members`;
  };

  const resolveById = (uidRaw) => {
    const uid = uidRaw == null ? null : Number(uidRaw);
    if (uid == null || isNaN(uid)) return null;
    return profiles?.[uid] || friends?.find?.((f) => Number(f.user_id) === uid) || null;
  };
  const resolveByName = (n) => {
    if (!n) return null;
    const byFriend = friends?.find?.((f) => f.nickname === n || f.name === n);
    if (byFriend) return byFriend;
    if (profiles) {
      for (const uid of Object.keys(profiles)) {
        const p = profiles[uid];
        if (p?.nickname === n || p?.name === n) return p;
      }
    }
    return null;
  };

  const participants = useMemo(() => {
    if (chat?.type === "dm") {
      // DM: me + counterpart (prefer navigation state, then name, then recent messages)
      const otherFromState = location.state?.counterpart;
      const other = otherFromState || resolveByName(headerTitle) || (() => {
        const ids = [];
        for (let i = messages.length - 1; i >= 0 && ids.length < 2; i--) {
          const sid = Number(messages[i]?.sender_id);
          if (sid == null || sid === myUserId) continue;
          if (!ids.includes(sid)) ids.push(sid);
        }
        return resolveById(ids[0]);
      })();
      const meEntry = {
        id: Number(myUserId),
        name: me?.nickname || me?.name || "나",
        isOwner: true,
        avatarUrl: me?.profile_image || "",
        profile_image: me?.profile_image || "",
      };
      const otherEntry = other
        ? {
            id: Number(other.user_id ?? other.id),
            name: other.nickname || other.name,
            isOwner: false,
            avatarUrl: other.profile_image || other.avatarUrl || "",
            profile_image: other.profile_image || other.avatarUrl || "",
          }
        : null;
      return otherEntry ? [meEntry, otherEntry] : [meEntry];
    }
    // Project: use invited participants provided on chat item and ensure 'me' is included
    const base = Array.isArray(chat?.participants) ? chat.participants : [];
    const out = base.map((p) => {
      const uid = Number(p.user_id ?? p.id);
      const nm = p.nickname || p.name || "";
      const img = p.profile_image || p.avatarUrl || "";
      return {
        id: uid,
        name: nm,
        isOwner: String(p.role || "") === "OWNER",
        avatarUrl: img,
        profile_image: img,
      };
    });
    const hasMe = out.some((u) => Number(u.id) === Number(myUserId));
    if (!hasMe) {
      out.unshift({
        id: Number(myUserId),
        name: me?.nickname || me?.name || "나",
        isOwner: true,
        avatarUrl: me?.profile_image || "",
        profile_image: me?.profile_image || "",
      });
    }
    return out;
  }, [chat?.type, headerTitle, messages, myUserId, me, profiles, friends]);

  // DM helpers
  const isDM = chat?.type === 'dm';
  const counterpartId = useMemo(() => {
    const other = (participants || []).find((p) => Number(p.id) !== Number(myUserId));
    return other ? Number(other.id) : null;
  }, [participants, myUserId]);
  const dmRoom = useMemo(() => {
    if (!isDM || !myUserId || !counterpartId) return null;
    return `direct_${Number(myUserId)}_${Number(counterpartId)}`;
  }, [isDM, myUserId, counterpartId]);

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
    // Build a map for quick lookup of stored images by message_id
    const imgMap = new Map();
    for (const it of Array.isArray(storageImages) ? storageImages : []) {
      if (it && it.id != null) imgMap.set(Number(it.id), it);
    }
    for (const m of messages) {
      const baseTs = m?.created_at || m?.updated_at || null;
      const dayKey = formatDateKey(baseTs);
      if (dayKey !== lastDay) {
        items.push({
          type: "sep",
          key: `sep-${dayKey}`,
          label: formatDateLabel(baseTs),
        });
        lastDay = dayKey;
      }
      // If image message has no inline content (e.g., stripped due to quota), restore from storage
      let msg = m;
      if (m?.message_type === "IMAGE" && (!m.content || typeof m.content !== "string")) {
        let rec = imgMap.get(Number(m.message_id));
        if (!rec) {
          // Fallback: find by same project and nearest created_at
          const targetTs = Date.parse(m?.created_at || m?.updated_at || "") || 0;
          let best = null;
          let bestDiff = Infinity;
          for (const it of Array.isArray(storageImages) ? storageImages : []) {
            if (Number(it.project_id) !== Number(pid)) continue;
            const ts = Date.parse(it.created_at || "") || 0;
            const diff = Math.abs(ts - targetTs);
            if (diff < bestDiff) {
              best = it;
              bestDiff = diff;
            }
          }
          rec = best;
        }
        if (rec?.dataUrl) {
          msg = { ...m, content: rec.dataUrl, file_url: rec.file_url || rec.dataUrl };
        }
      }
      items.push({ type: "msg", key: m.message_id, msg });
    }
    return items;
  }, [messages, storageImages]);

   // ensure message array once per pid
   useEffect(() => {
      if (!pid) return;
      useChatStore.getState().ensureMessages(pid);
   }, [pid]);

   // socket.io lifecycle effect (depend only on pid)
  useEffect(() => {
    if (!pid) return;
    // Initial REST load to hydrate from server
    (async () => {
      try {
        const res = await fetch(getApiUrl(pid), {
          method: 'GET',
          credentials: 'include',
          headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
        });
        if (!res.ok) throw new Error('failed');
        const data = await res.json();
        const list = Array.isArray(data?.messages) ? data.messages : [];
        const normalized = list.map((m) =>
          m?.message_type === 'IMAGE'
            ? { ...m, file_url: m?.media?.file_url || m?.file_url || m?.content }
            : m,
        );
        const chron = [...normalized].reverse();
        const state = useChatStore.getState();
        state.ensureMessages(pid);
        const existing = state.messages[String(pid)] || [];
        const ids = new Set(existing.map(m => m.message_id));
        for (const m of chron) {
          if (!ids.has(m.message_id)) state.addMessage(pid, m);
        }
      } catch {}

      try {
        const res2 = await fetch(getMembersUrl(pid), {
          method: 'GET',
          credentials: 'include',
          headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
        });
        if (!res2.ok) throw new Error('failed');
        const data2 = await res2.json();
        const members = Array.isArray(data2?.members) ? data2.members : [];
        const mapped = members.map((m) => {
          const ui = m?.user_info || {};
          const uid = Number(m?.user_id);
          return {
            user_id: uid,
            role: m?.role,
            nickname: ui?.nickname || ui?.name || '',
            name: ui?.name || ui?.nickname || '',
            profile_image: ui?.profile_image || ui?.avatarUrl || '',
          };
        });
        useChatStore.getState().setChatParticipants(pid, mapped);
      } catch {}
    })();

   const socket = io(SOCKET_URL, {
      path: '/socket.io',
      // 브라우저에서 credentials(쿠키) 전송을 잠시 비활성화
      withCredentials: false,
      // 서버가 직접 WS를 허용하지 않는 경우 폴링으로 연결 후 업그레이드
      transports: ['websocket', 'polling'],
      reconnectionAttempts: 5,
      timeout: 10000,
   });
    socketRef.current = socket;

    socket.on('connect', () => {
      const userInfo = {
        user_id: Number(myUserId),
        name:
          useUserStore.getState().me?.nickname ||
          useUserStore.getState().me?.name ||
          '나',
      };
      if (isDM && counterpartId) {
        socket.emit('join_direct_chat', {
          user_id: Number(myUserId),
          friend_id: Number(counterpartId),
          name: userInfo.name,
        });
      } else {
        socket.emit('join_room', { room: String(pid), user_info: userInfo });
      }
    });

    socket.on('connect_error', (err) => {
      console.error('[socket connect_error]', {
        message: err?.message,
        description: err?.description,
        type: err?.type,
        data: err?.data,
        code: err?.code,
      });
    });
    socket.on('error', (err) => {
      console.error('[socket error]', err);
    });
    socket.on('disconnect', (reason) => {
      console.warn('[socket disconnect]', reason);
    });
    socket.io.on('reconnect_attempt', (n) => {
      console.log('[io reconnect_attempt]', n);
    });
    socket.io.on('reconnect', (n) => {
      console.log('[io reconnect]', n);
    });
    socket.io.on('reconnect_error', (e) => {
      console.error('[io reconnect_error]', e);
    });
    socket.io.on('reconnect_failed', () => {
      console.error('[io reconnect_failed]');
    });
    socket.io.on('ping', () => {
      console.log('[io ping]');
    });
    socket.io.on('pong', (latency) => {
      console.log('[io pong]', latency, 'ms');
    });
    // Engine (low-level) diagnostics
    try {
      const engine = socket.io.engine;
      console.log('[engine transport]', engine.transport?.name);
      engine.on('upgrade', (t) => {
        console.log('[engine upgrade]', t?.name);
      });
      engine.on('close', (reason) => {
        console.warn('[engine close]', reason);
      });
      engine.on('error', (err) => {
        console.error('[engine error]', err);
      });
    } catch {}

    // Message events
    socket.on('chat_message', (data) => {
      if (!data) return;
      const mid = data?.message_id ?? Date.now();
      const proj = Number(data?.room_id ?? pid);
      const normalized = {
        message_id: mid,
        project_id: proj,
        sender_id: data.user_id,
        content: data.content,
        message_type: data.message_type,
        canvas_id: data.canvas_id ?? null,
        file_url: data.message_type === 'IMAGE' ? (data.file_url || data.content) : undefined,
        created_at: data.timestamp,
        updated_at: data.timestamp,
      };
      useChatStore.getState().addMessage(pid, normalized);
    });

    // Typed payloads from server (e.g., DM)
    socket.on('message', (payload) => {
      if (!payload || typeof payload !== 'object') return;
      if (payload.type === 'connection_established') return;
      if (payload.type === 'image_processing') return;
      if (payload.type === 'error') {
        console.error('[socket error]', payload.message);
        return;
      }
      if (payload.type === 'message') {
        const mid = payload?.message_id ?? Date.now();
        const normalized = {
          message_id: mid,
          project_id: Number(pid),
          sender_id: payload.user_id,
          content: payload.content,
          message_type: payload.message_type,
          canvas_id: payload.canvas_id ?? null,
          file_url: payload.message_type === 'IMAGE' ? (payload.file_url || payload.content) : undefined,
          created_at: payload.timestamp,
          updated_at: payload.timestamp,
        };
        useChatStore.getState().addMessage(pid, normalized);
      }
    });

    socket.on('image_processing', () => {
      // optionally show loader
    });
    socket.on('image_error', (err) => {
      console.error('Image error:', err?.message || err);
    });
    socket.on('user_joined', () => {
      // optionally presence
    });
    socket.on('user_left', () => {
      // optionally presence
    });
    socket.on('connection_established', () => {
      // optional ack
    });

    return () => {
      try { socket.emit('leave_room', { room: String(pid) }); } catch {}
      try { socket.disconnect(); } catch {}
      socketRef.current = null;
    };
  }, [pid, myUserId, isDM, dmRoom, counterpartId]);

  const handleSend = () => {
    const content = input.trim();
    if (!content || !socketRef.current) return;
    try {
      socketRef.current.emit('send_message', {
        room: isDM && dmRoom ? dmRoom : String(pid),
        message_data: {
          user_id: Number(myUserId),
          message_type: 'TEXT',
          content,
          timestamp: new Date().toISOString(),
        },
      });
    } catch {}
   // Optimistic add since server may exclude sender in broadcast
   const now = new Date().toISOString();
   useChatStore.getState().addMessage(pid, {
     message_id: Date.now(),
     project_id: pid,
     sender_id: myUserId,
     content,
     message_type: 'TEXT',
     canvas_id: null,
     created_at: now,
     updated_at: now,
   });
   setInput('');
   // Reconcile shortly after send
   setTimeout(async () => {
     try {
       const res = await fetch(getApiUrl(pid), {
         method: 'GET',
         credentials: 'include',
         headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
       });
       if (!res.ok) return;
       const data = await res.json();
       const list = Array.isArray(data?.messages) ? data.messages : [];
       const normalized = list.map((m) =>
         m?.message_type === 'IMAGE'
           ? {
               ...m,
               file_url: m?.media?.file_url || m?.file_url || m?.content,
             }
           : m,
       );
       const state = useChatStore.getState();
       const existing = state.messages[String(pid)] || [];
       const ids = new Set(existing.map(m => m.message_id));
       for (const m of [...normalized].reverse()) {
         if (!ids.has(m.message_id)) state.addMessage(pid, m);
       }
     } catch {}
   }, 1200);
 };

  const handleSendImage = dataUrl => {
    if (!dataUrl || !socketRef.current) return;
    // dataUrl format: data:image/{ext};base64,{base64}
    const [header, base64] = String(dataUrl).split(',');
    let ext = 'png';
    const m = /^data:image\/(\w+);base64$/.exec(header || '');
    if (m && m[1]) ext = m[1];
    const fileName = `image.${ext}`;

    try {
      socketRef.current.emit('send_message', {
        room: isDM && dmRoom ? dmRoom : String(pid),
        message_data: {
          user_id: Number(myUserId),
          message_type: 'IMAGE',
          content: `${header},${base64}`,
          file_name: fileName,
          file_extension: ext,
          timestamp: new Date().toISOString(),
        },
      });
    } catch {}
   // Optimistic add image message using local dataUrl
   const now = new Date().toISOString();
   useChatStore.getState().addMessage(pid, {
     message_id: Date.now(),
     project_id: pid,
     sender_id: myUserId,
     content: dataUrl,
     message_type: 'IMAGE',
     canvas_id: null,
     file_url: dataUrl,
     created_at: now,
     updated_at: now,
   });
   // Reconcile to fetch server-side finalized URL/canvas_id
   setTimeout(async () => {
     try {
       const res = await fetch(getApiUrl(pid), {
         method: 'GET',
         credentials: 'include',
         headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
       });
       if (!res.ok) return;
       const data = await res.json();
       const list = Array.isArray(data?.messages) ? data.messages : [];
       const normalized = list.map((m) =>
         m?.message_type === 'IMAGE'
           ? { ...m, file_url: m?.media?.file_url || m?.file_url || m?.content }
           : m,
       );
       const state = useChatStore.getState();
       const existing = state.messages[String(pid)] || [];
       const ids = new Set(existing.map(m => m.message_id));
       for (const m of [...normalized].reverse()) {
         if (!ids.has(m.message_id)) state.addMessage(pid, m);
       }
     } catch {}
   }, 2000);
 };

   const openImage = msg => {
     const imageSrc = msg?.file_url || msg?.content || null;
     if (!imageSrc) return;
     // If canvas_id exists, go to canvas page. Otherwise, show preview.
     if (msg?.canvas_id != null) {
      useDrawingStore.getState().setCanvasImageUrl(imageSrc);
      navigate(`/canvas/${msg.canvas_id}`);
    } else {
      setSelectedImage(imageSrc);
    }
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
        <button
          aria-label="menu"
          onClick={() => setMenuOpen((v) => !v)}
          className="chatroom__menu"
        >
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
        {renderItems.map((it) =>
          it.type === 'sep' ? (
            <div key={it.key} className="chatroom__date-sep">
              <span className="chatroom__date-sep-label">{it.label}</span>
            </div>
          ) : (
            <ChatBubble
              key={it.key}
              message={it.msg}
              isMine={Number(it.msg.sender_id) === Number(myUserId)}
              name={it.msg.sender_name}
              avatarUrl={it.msg.sender_avatar}
              onImageClick={openImage}
            />
          )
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
          }}
        >
          <img
            src={selectedImage}
            alt="preview"
            style={{
              maxWidth: '90vw',
              maxHeight: '90vh',
              borderRadius: 8,
              boxShadow: '0 8px 24px rgba(0,0,0,0.6)',
            }}
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
    </div>
  );
};

export default ChatRoom;
