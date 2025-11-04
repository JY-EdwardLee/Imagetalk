import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import useDrawingStore from '../../store/drawingStore';
import ChatBubble from './ChatBubble';
import ChatField from './ChatField';
import ChatSidePanel from './ChatSidePanel';
import './ChatRoom.css';
import { useUserStore } from '../../store/userStore';
import ProjectImage from '../chatlist/ProjectImage';

// use global socket singleton
import { getSocket } from '../../socket/client';
// auth headers not required in test stage

const SOCKET_URL = 'https://dev.ssafy-playcon.co.kr/';
const API_URL = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || SOCKET_URL;
const MEDIA_BASE = import.meta.env.VITE_MEDIA_BASE_URL || SOCKET_URL;

const withSlash = s => (s?.endsWith('/') ? s : `${s}/`);
const isDataUrl = v => typeof v === 'string' && v.startsWith('data:');
const buildImageUrl = (userId, fileName) => {
   const base = withSlash(MEDIA_BASE);
   const uid = Number(userId);
   // Guard: do not treat data URLs as a server file name
   if (!Number.isFinite(uid) || !fileName || isDataUrl(fileName)) return null;
   return `${base}media/${uid}/${fileName}`;
};

const EMPTY_MESSAGES = [];

const ChatRoom = () => {
   const { projectId } = useParams();
   const location = useLocation();
   const navigate = useNavigate();
   const isDirectId = typeof projectId === 'string' && projectId.startsWith('direct_');
   const pid = isDirectId ? null : Number(projectId);
   const headerTitle = location.state?.title || (pid ? `프로젝트 #${pid}` : '');
   const storageImages = useChatStore(s => s.storageImages);
   // DM helpers (early): decide if DM and compute dmRoom first to avoid TDZ
   const isDM = (typeof projectId === 'string' && projectId.startsWith('direct_')) || false;
   // For backend compliance: map DM to numeric project project_id
   const [dmProjectId, setDmProjectId] = useState(null);
   const dmRoom = useMemo(() => {
      if (!isDM) return null;
      const idFromRoute = typeof projectId === 'string' && projectId.startsWith('direct_') ? String(projectId) : null;
      return idFromRoute;
   }, [isDM, projectId]);

   const chat = useChatStore(s => {
      const targetId = isDirectId ? String(dmRoom || String(projectId)) : String(pid);
      return s.chats.find(c => String(c.id) === targetId);
   });
   const [input, setInput] = useState('');
   const [menuOpen, setMenuOpen] = useState(false);
   const [selectedImage, setSelectedImage] = useState(null);
   const socketRef = useRef(null);
   const bodyRef = useRef(null);
   // (no pending queue needed when using project-based DM)

   // Lightweight toast
   const [toast, setToast] = useState(null);
   const toastTimerRef = useRef(null);
   const showToast = (msg, ms = 1500) => {
      try {
         if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
      } catch {
         /* ignore */
      }
      setToast(String(msg || ''));
      toastTimerRef.current = setTimeout(() => setToast(null), ms);
   };
   const me = useUserStore(s => s.me);
   const profiles = useUserStore(s => s.profiles);
   const friends = useUserStore(s => s.friends);
   const myUserId = useMemo(() => me?.user_id ?? 1, [me?.user_id]);

   const getApiUrl = project_id => {
      return `${withSlash(API_URL)}chat/projects/${project_id}/messages`;
   };

   const getMembersUrl = project_id => {
      return `${withSlash(API_URL)}chat/projects/${project_id}/members`;
   };

   const resolveById = uidRaw => {
      const uid = uidRaw == null ? null : Number(uidRaw);
      if (uid == null || isNaN(uid)) return null;
      return profiles?.[uid] || friends?.find?.(f => Number(f.user_id) === uid) || null;
   };
   const resolveByName = n => {
      if (!n) return null;
      const byFriend = friends?.find?.(f => f.nickname === n || f.name === n);
      if (byFriend) return byFriend;
      if (profiles) {
         for (const uid of Object.keys(profiles)) {
            const p = profiles[uid];
            if (p?.nickname === n || p?.name === n) return p;
         }
      }
      return null;
   };

   // Messages snapshot for participants calculation only (uses route-derived key)
   const routeKey = isDirectId ? String(projectId) : String(pid || '');
   const messagesForParticipants = useChatStore(s => {
      const key = routeKey;
      return key && s.messages[key] ? s.messages[key] : EMPTY_MESSAGES;
   });

   const participants = useMemo(() => {
      if (chat?.type === 'dm') {
         // DM: me + counterpart (prefer navigation state, then name, then recent messages)
         const otherFromState = location.state?.counterpart;
         const other =
            otherFromState ||
            resolveByName(headerTitle) ||
            (() => {
               const ids = [];
               for (let i = messagesForParticipants.length - 1; i >= 0 && ids.length < 2; i--) {
                  const sid = Number(messagesForParticipants[i]?.sender_id);
                  if (sid == null || sid === myUserId) continue;
                  if (!ids.includes(sid)) ids.push(sid);
               }
               return resolveById(ids[0]);
            })();
         const meEntry = {
            id: Number(myUserId),
            name: me?.nickname || me?.name || '나',
            isOwner: true,
            avatarUrl: me?.profile_image || '',
            profile_image: me?.profile_image || '',
         };
         const otherEntry = other
            ? {
                 id: Number(other.user_id ?? other.id),
                 name: other.nickname || other.name,
                 isOwner: false,
                 avatarUrl: other.profile_image || other.avatarUrl || '',
                 profile_image: other.profile_image || other.avatarUrl || '',
              }
            : null;
         return otherEntry ? [meEntry, otherEntry] : [meEntry];
      }
      // Project: use invited participants provided on chat item and ensure 'me' is included
      const base = Array.isArray(chat?.participants) ? chat.participants : [];
      const out = base.map(p => {
         const uid = Number(p.user_id ?? p.id);
         const nm = p.nickname || p.name || '';
         const img = p.profile_image || p.avatarUrl || '';
         return {
            id: uid,
            name: nm,
            isOwner: String(p.role || '') === 'OWNER',
            avatarUrl: img,
            profile_image: img,
         };
      });
      const hasMe = out.some(u => Number(u.id) === Number(myUserId));
      if (!hasMe) {
         out.unshift({
            id: Number(myUserId),
            name: me?.nickname || me?.name || '나',
            isOwner: true,
            avatarUrl: me?.profile_image || '',
            profile_image: me?.profile_image || '',
         });
      }
      return out;
   }, [chat?.type, headerTitle, messagesForParticipants, myUserId, me, profiles, friends]);

   // DM helpers
   // Note: isDM already computed from route; chat?.type may be unset on first render
   const counterpartId = useMemo(() => {
      const other = (participants || []).find(p => Number(p.id) !== Number(myUserId));
      return other ? Number(other.id) : null;
   }, [participants, myUserId]);
   // Fallback: parse counterpart from dmRoom pattern if not resolved from participants
   const parsedCounterpartId = useMemo(() => {
      if (counterpartId) return Number(counterpartId);
      const m = /^direct_(\d+)_(\d+)$/.exec(String(dmRoom || ''));
      if (!m) return null;
      const a = Number(m[1]);
      const b = Number(m[2]);
      const meId = Number(myUserId);
      if (meId === a) return b;
      if (meId === b) return a;
      return null;
   }, [counterpartId, dmRoom, myUserId]);

   const roomKey = useMemo(
      () => (isDM ? (dmProjectId != null ? String(dmProjectId) : dmRoom ? String(dmRoom) : null) : String(pid || '')),
      [isDM, dmProjectId, dmRoom, pid],
   );

   // Actual messages for rendering and reconciliation: prefer roomKey, fallback to routeKey
   const messages = useChatStore(s => {
      const primary = roomKey;
      if (primary && s.messages[primary]) return s.messages[primary];
      const fallback = routeKey;
      return fallback && s.messages[fallback] ? s.messages[fallback] : EMPTY_MESSAGES;
   });

   // Ensure DM chat exists when arriving via direct link before any message arrives
   useEffect(() => {
      if (!isDM) return;
      if (!dmRoom) return;
      if (chat) return;
      try {
         const st = useChatStore.getState();
         const myId = Number(myUserId);
         const otherId = Number(parsedCounterpartId);
         const resolve = uid => profiles?.[uid] || friends?.find?.(f => Number(f.user_id) === uid) || {};
         const mePart = me
            ? { user_id: myId, id: myId, name: me.name, nickname: me.nickname, profile_image: me.profile_image }
            : { user_id: myId, id: myId };
         const otherP = otherId ? resolve(otherId) : {};
         const otherPart = otherId
            ? {
                 user_id: otherId,
                 id: otherId,
                 name: otherP?.name,
                 nickname: otherP?.nickname ?? otherP?.name,
                 profile_image: otherP?.profile_image ?? otherP?.avatarUrl ?? '',
              }
            : null;
         const parts = [mePart, otherPart].filter(Boolean);
         const name = otherPart?.nickname || otherPart?.name || headerTitle || 'DM';
         const ensured = st.ensureDMChat(name, String(dmRoom), parts);
         if (ensured?.id) {
            useChatStore.getState().setChatParticipants?.(ensured.id, parts);
         }
         st.ensureMessages(String(dmRoom));
      } catch (e) {
         console.warn('[ensure dm on mount error]', e);
      }
   }, [isDM, dmRoom, chat, parsedCounterpartId, myUserId, me, profiles, friends, headerTitle]);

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
               type: 'sep',
               key: `sep-${dayKey}`,
               label: formatDateLabel(baseTs),
            });
            lastDay = dayKey;
         }
         // If image message has no inline content (e.g., stripped due to quota), restore from storage
         let msg = m;
         if (m?.message_type === 'IMAGE' && (!m.content || typeof m.content !== 'string')) {
            let rec = imgMap.get(Number(m.message_id));
            if (!rec) {
               // Fallback: find by same project and nearest created_at
               const targetTs = Date.parse(m?.created_at || m?.updated_at || '') || 0;
               let best = null;
               let bestDiff = Infinity;
               for (const it of Array.isArray(storageImages) ? storageImages : []) {
                  if (Number(it.project_id) !== Number(pid)) continue;
                  const ts = Date.parse(it.created_at || '') || 0;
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
         items.push({ type: 'msg', key: m.message_id, msg });
      }
      return items;
   }, [messages, storageImages]);

   // Scroll to bottom on mount and whenever rendered items change
   useEffect(() => {
      try {
         const el = bodyRef.current;
         if (!el) return;
         el.scrollTop = el.scrollHeight;
      } catch {}
   }, [renderItems.length]);

   // (removed periodic REST polling; rely on socket events and initial load)

   // Ensure DM has a backing numeric project_id (create or reuse existing)
   useEffect(() => {
      if (!isDM) return;
      if (!parsedCounterpartId) return;
      (async () => {
         try {
            const base = withSlash(API_URL);
            const url = `${base}chat/direct-chat?user_id=${Number(myUserId)}&friend_id=${Number(parsedCounterpartId)}`;
            const res = await fetch(url, {
               method: 'POST',
               credentials: 'include',
            });
            if (res.ok) {
               const data = await res.json();
               const proj = Number(data?.project_id);
               if (Number.isFinite(proj)) {
                  setDmProjectId(proj);
                  return;
               }
            } else {
               const status = res.status;
               const txt = await res.text().catch(() => '');
               console.warn('[dm project ensure failed]', status, txt);
               // Fallback: discover existing DM project by listing and checking members
               const listUrl = `${base}chat/projects/${Number(myUserId)}`;
               const listRes = await fetch(listUrl, {
                  method: 'GET',
                  credentials: 'include',
                  headers: { 'Content-Type': 'application/json' },
               });
               if (listRes.ok) {
                  const listData = await listRes.json();
                  const projects = Array.isArray(listData?.projects) ? listData.projects : [];
                  // pick direct projects
                  for (const p of projects) {
                     if (String(p?.chat_type) !== 'direct') continue;
                     const mUrl = `${base}chat/projects/${Number(p.project_id)}/members`;
                     const mRes = await fetch(mUrl, {
                        method: 'GET',
                        credentials: 'include',
                        headers: { 'Content-Type': 'application/json' },
                     });
                     if (!mRes.ok) continue;
                     const mData = await mRes.json();
                     const members = Array.isArray(mData?.members) ? mData.members : [];
                     const hasFriend = members.some(m => Number(m?.user_id) === Number(parsedCounterpartId));
                     const hasMe = members.some(m => Number(m?.user_id) === Number(myUserId));
                     if (hasFriend && hasMe) {
                        setDmProjectId(Number(p.project_id));
                        return;
                     }
                  }
               }
               showToast('DM 방을 찾지 못했습니다.');
            }
         } catch (e) {
            console.warn('[dm project ensure error]', e);
         }
      })();
   }, [isDM, parsedCounterpartId, myUserId]);

   // socket.io lifecycle effect (depend only on room identity)
   useEffect(() => {
      // Initial REST only for project rooms
      if (!isDM) {
         (async () => {
            // Validate pid
            if (!Number.isFinite(Number(pid))) {
               console.warn('[init guard] invalid project id', pid);
               showToast('잘못된 프로젝트 방입니다. 목록으로 돌아갑니다.');
               setTimeout(() => navigate('/', { state: { openSidebar: true } }), 1200);
               return;
            }
            try {
               const url = getApiUrl(pid);
               const res = await fetch(url, {
                  method: 'GET',
                  credentials: 'include',
                  headers: { 'Content-Type': 'application/json' },
               });
               if (!res.ok) {
                  const body = await res.text().catch(() => '');
                  console.warn('[init messages http error]', { status: res.status, url, body });
                  showToast('채팅 불러오기에 실패했습니다.');
                  if (res.status === 404 || res.status === 400) {
                     setTimeout(() => navigate('/', { state: { openSidebar: true } }), 1200);
                  }
                  return;
               }
               const data = await res.json();
               const list = Array.isArray(data?.messages) ? data.messages : [];
               const normalized = list.map(m => {
                  if (m?.message_type === 'IMAGE') {
                     // Prefer media-provided filename; do NOT fall back to data URL as filename
                     const rawName = m?.media?.file_name || m?.media?.file_url || '';
                     const fileName = isDataUrl(rawName) ? '' : rawName;
                     const built = buildImageUrl(m?.sender_id, fileName);
                     const url = built || (isDataUrl(m?.file_url) ? m?.file_url : null) || (isDataUrl(m?.content) ? m?.content : null);
                     return { ...m, file_url: url || '' };
                  }
                  return m;
               });
               const state = useChatStore.getState();
               state.ensureMessages(pid);
               const existing = state.messages[String(pid)] || [];
               const ids = new Set(existing.map(m => m.message_id));
               for (const m of [...normalized].reverse()) {
                  if (!ids.has(m.message_id)) state.addMessage(pid, m);
               }
            } catch (e) {
               console.warn('[init messages error]', e);
            }

            try {
               const url2 = getMembersUrl(pid);
               const res2 = await fetch(url2, {
                  method: 'GET',
                  credentials: 'include',
                  headers: { 'Content-Type': 'application/json' },
               });
               if (!res2.ok) {
                  const body2 = await res2.text().catch(() => '');
                  console.warn('[init members http error]', { status: res2.status, url: url2, body: body2 });
                  return;
               }
               const data2 = await res2.json();
               const members = Array.isArray(data2?.members) ? data2.members : [];
               const mapped = members.map(m => {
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
               useChatStore.getState().setChatParticipants?.(pid, mapped);
            } catch (e) {
               console.warn('[init members error]', e);
            }
         })();
      }
      // attach to global socket for room join only
      const socket = getSocket();
      if (!socket) return;
      socketRef.current = socket;

      // Minimal diagnostics
      console.log('[chatroom] mount', { roomKey, isDM, connected: socket.connected });
      const onConnect = () => console.log('[socket] connected');
      const onConnectError = err => console.warn('[socket] connect_error', err?.message || err);
      const onDisconnect = reason => console.warn('[socket] disconnect', reason);
      socket.on('connect', onConnect);
      socket.on('connect_error', onConnectError);
      socket.on('disconnect', onDisconnect);

      // image processing status and canvas updates (server S→C events)
      const onImageProcessing = () => {
         try {
            showToast('이미지 업로드 중…');
         } catch (e) {
            void e;
         }
      };
      const onCanvasUpdate = data => {
         console.log('[canvas_update]', data);
      };
      socket.on('image_processing', onImageProcessing);
      socket.on('canvas_update', onCanvasUpdate);
      const onImageComplete = data => {
         try {
            const key = String(roomKey || pid);
            if (!key) return;
            const url = buildImageUrl(data?.user_id, data?.content) || data?.file_url || data?.content;
            const normalized = {
               message_id: data?.message_id ?? Date.now(),
               project_id: key,
               sender_id: data?.user_id,
               content: url,
               message_type: 'IMAGE',
               canvas_id: data?.canvas_id ?? null,
               file_url: url,
               created_at: data?.timestamp,
               updated_at: data?.timestamp,
            };
            const st = useChatStore.getState();
            st.ensureMessages(key);
            st.addMessage(key, normalized);
         } catch (e) {
            console.warn('[image_complete handler error]', e);
         }
      };
      socket.on('image_complete', onImageComplete);

      // Fallback listener: when server omits room_id, append to current room
      const onChatMessage = data => {
         try {
            if (!data) return;
            if (data.room_id != null) return; // let global handler process
            const key = String(roomKey || pid);
            if (!key) return;
            const url =
               data.message_type === 'IMAGE'
                  ? (isDataUrl(data.content) ? data.content : (buildImageUrl(data.user_id, data.content) || data.file_url || data.content))
                  : data.content;
            const normalized = {
               message_id: data?.message_id ?? Date.now(),
               project_id: key,
               sender_id: data.user_id,
               content: url,
               message_type: data.message_type,
               canvas_id: data.canvas_id ?? null,
               file_url: data.message_type === 'IMAGE' ? url : undefined,
               created_at: data.timestamp,
               updated_at: data.timestamp,
            };
            const st = useChatStore.getState();
            st.ensureMessages(key);
            st.addMessage(key, normalized);
         } catch (e) {
            console.warn('[local chat_message handler error]', e);
         }
      };
      socket.on('chat_message', onChatMessage);

      const userInfo = {
         user_id: Number(myUserId),
         name: useUserStore.getState().me?.nickname || useUserStore.getState().me?.name || '나',
      };
      try {
         if (isDM) {
            if (!dmProjectId) {
               console.log('[socket join skipped] DM project not ready');
            } else {
               const payload = { room: String(dmProjectId), user_info: userInfo };
               console.log('[socket emit] join_room (dm)', payload);
               socket.emit('join_room', payload);
            }
         } else {
            const payload = { room: String(roomKey || pid), user_info: userInfo };
            console.log('[socket emit] join_room', payload);
            if (payload.room) socket.emit('join_room', payload);
         }
      } catch (e) {
         console.warn('[join error]', e);
      }

      return () => {
         console.log('[chatroom] unmount');
         socket.off('connect', onConnect);
         socket.off('connect_error', onConnectError);
         socket.off('disconnect', onDisconnect);
         socket.off('image_processing', onImageProcessing);
         socket.off('canvas_update', onCanvasUpdate);
         socket.off('image_complete', onImageComplete);
         socket.off('chat_message', onChatMessage);
         try {
            if (roomKey) {
               socket.emit('leave_room', { room: String(roomKey) });
            }
         } catch (e) {
            console.warn('[leave error]', e);
         }
         socketRef.current = null;
      };
   }, [roomKey, isDM, pid, dmProjectId, myUserId]);

   const openImage = async msg => {
      const imageSrc = msg?.file_url || msg?.content || null;
      if (!imageSrc) return;
      const project = isDM ? Number(dmProjectId) : Number(pid);
      const rawCanvasId = msg?.canvas_id ?? msg?.canvasId ?? msg?.canvas?.canvas_id;
      const canvasId = rawCanvasId != null ? Number(rawCanvasId) : null;
      const mediaId = Number(msg?.media?.media_id ?? msg?.media_id);

      // 항상 캔버스에서 해당 이미지를 표시하도록 전역 상태 설정
      try {
         useDrawingStore.getState().setCanvasImageUrl(imageSrc);
      } catch (e) {
         void e;
      }

      // 1) 이미 캔버스 ID가 있으면 그대로 이동
      if (Number.isFinite(canvasId)) {
         console.log('[nav] to canvas by id', canvasId);
         navigate(`/canvas/${canvasId}`);
         return;
      }

      // 2) 백엔드에 캔버스 방 생성 요청 (media_id, project_id 필요)
      if (Number.isFinite(mediaId) && Number.isFinite(project)) {
         try {
            const base = withSlash(API_URL);
            const url = `${base}canvas/create?user_id=${Number(myUserId)}`;
            const res = await fetch(url, {
               method: 'POST',
               credentials: 'include',
               headers: { 'Content-Type': 'application/json' },
               body: JSON.stringify({ media_id: mediaId, project_id: project }),
            });
            if (res.ok) {
               const data = await res.json();
               const newCanvasId = Number(data?.canvas_id ?? data?.canvas?.canvas_id ?? data?.canvas_room?.canvas_id);
               if (Number.isFinite(newCanvasId)) {
                  console.log('[nav] to new canvas', newCanvasId);
                  navigate(`/canvas/${newCanvasId}`);
                  return;
               }
            } else {
               const body = await res.text().catch(() => '');
               console.warn('[canvas create http error]', res.status, body);
            }
         } catch (e) {
            console.warn('[canvas create error]', e);
         }
      }

      // 3) 실패 시: 최소한 캔버스 페이지로 이동해 로컬 캔버스로 사용
      console.log('[nav] fallback to /canvas');
      navigate('/canvas');
   };

   const closeImage = () => setSelectedImage(null);

   const handleSend = () => {
      const content = input.trim();
      if (!content || !socketRef.current) return;
      try {
         if (isDM) {
            if (!dmProjectId) {
               showToast('연결 중…');
               return;
            }
            const room = String(dmProjectId);
            socketRef.current.emit('send_message', {
               room,
               message_data: {
                  user_id: Number(myUserId),
                  message_type: 'TEXT',
                  content,
                  timestamp: new Date().toISOString(),
               },
            });
         } else {
            socketRef.current.emit('send_message', {
               room: String(roomKey || pid),
               message_data: {
                  user_id: Number(myUserId),
                  message_type: 'TEXT',
                  content,
                  timestamp: new Date().toISOString(),
               },
            });
         }
      } catch (e) {
         console.warn('[send error]', e);
      }
      // Optimistic add for TEXT
      try {
         const now = new Date().toISOString();
         useChatStore.getState().addMessage(roomKey || pid, {
            message_id: Date.now(),
            project_id: roomKey || pid,
            sender_id: myUserId,
            content,
            message_type: 'TEXT',
            canvas_id: null,
            created_at: now,
            updated_at: now,
         });
      } catch (e) {
         console.warn('[optimistic text add error]', e);
      }
      setInput('');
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
         if (isDM) {
            if (!dmProjectId) {
               showToast('연결 중…');
               return;
            }
            const room = String(dmProjectId);
            socketRef.current.emit('send_message', {
               room,
               message_data: {
                  user_id: Number(myUserId),
                  message_type: 'IMAGE',
                  content: `${header},${base64}`,
                  file_name: fileName,
                  file_extension: ext,
                  timestamp: new Date().toISOString(),
               },
            });
         } else {
            socketRef.current.emit('send_message', {
               room: String(roomKey || pid),
               message_data: {
                  user_id: Number(myUserId),
                  message_type: 'IMAGE',
                  content: `${header},${base64}`,
                  file_name: fileName,
                  file_extension: ext,
                  timestamp: new Date().toISOString(),
               },
            });
         }
      } catch (e) {
         console.warn('[send image error]', e);
      }

      // Optimistic add for IMAGE
      try {
         const now = new Date().toISOString();
         useChatStore.getState().addMessage(roomKey || pid, {
            message_id: Date.now(),
            project_id: roomKey || pid,
            sender_id: myUserId,
            content: dataUrl,
            message_type: 'IMAGE',
            canvas_id: null,
            file_url: dataUrl,
            created_at: now,
            updated_at: now,
         });
      } catch (e) {
         console.warn('[optimistic image add error]', e);
      }
   };

   if (isDM && !dmRoom) {
      return (
         <div className="chatroom" style={{ padding: 16 }}>
            DM 방을 준비 중입니다… 잠시만 기다려 주세요.
         </div>
      );
   }
   if (!roomKey) {
      return (
         <div className="chatroom" style={{ padding: 16 }}>
            잘못된 채팅방입니다. 채팅 목록에서 방을 선택해 주세요.
         </div>
      );
   }

   return (
      <div className="chatroom">
         <div className="chatroom__header">
            <Link to="/" state={{ openSidebar: true }} aria-label="back" className="chatroom__back">←</Link>
            <div className="chatroom__header-info">
               <div className="chatroom__avatar">
                  <ProjectImage
                     type={chat?.type || (isDM ? 'dm' : 'project')}
                     participants={participants?.map(p => ({ id: p.id, profile_image: p.profile_image }))}
                     name={headerTitle}
                     size={36}
                  />
               </div>
               <div className="chatroom__title-wrap">
                  <div className="chatroom__title-text">{headerTitle}</div>
                  <div className="chatroom__subtitle">
                     {participants && participants.length > 0
                        ? participants.map(p => p.name).join(', ')
                        : ''}
                  </div>
               </div>
            </div>
            <button aria-label="menu" onClick={() => setMenuOpen(v => !v)} className="chatroom__menu">≡</button>
            <ChatSidePanel
               open={menuOpen}
               title={headerTitle}
               myUserId={myUserId}
               participants={participants}
               onClose={() => setMenuOpen(false)}
               projectId={Number(projectId)}
            />
         </div>

         <div className="chatroom__body" ref={bodyRef}>
            {renderItems.map(it =>
               it.type === 'sep' ? (
                  <div key={it.key} className="chatroom__date-sep">
                     <span className="chatroom__date-sep-label">{it.label}</span>
                  </div>
               ) : (
                  (() => {
                     const sid = Number(it.msg.sender_id);
                     const prof = profiles?.[sid] || friends?.find?.(f => Number(f.user_id) === sid) || {};
                     const displayName = prof?.nickname || prof?.name || it.msg.sender_name;
                     const avatar = prof?.profile_image || it.msg.sender_avatar;
                     return (
                        <ChatBubble
                           key={it.key}
                           message={it.msg}
                           isMine={Number(it.msg.sender_id) === Number(myUserId)}
                           name={displayName}
                           avatarUrl={avatar}
                           onImageClick={openImage}
                        />
                     );
                  })()
               ),
            )}
         </div>

         <div className="chatroom__field">
            <ChatField
               value={input}
               onChange={setInput}
               onSend={handleSend}
               onSendImage={handleSendImage}
               placeholder="메시지를 입력하세요."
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
         {toast && (
            <div
               style={{
                  position: 'fixed',
                  left: 0,
                  right: 0,
                  bottom: 72, // lift above input area
                  margin: '0 auto',
                  maxWidth: 480,
                  background: 'rgba(0,0,0,0.8)',
                  color: '#fff',
                  padding: '8px 12px',
                  borderRadius: 8,
                  textAlign: 'center',
                  zIndex: 2000,
                  pointerEvents: 'none', // do not block clicks
               }}>
               {toast}
            </div>
         )}
      </div>
   );
};

export default ChatRoom;
