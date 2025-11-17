import { useEffect, useState, useMemo, useRef, useCallback, useContext } from 'react';
import { useParams, useNavigate, useLocation, Link } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import useDrawingStore from '../../store/drawingStore';
import { useAuthStore } from '../../store/auth';
import { ToastContext } from '../../contexts/ToastContext';
import { formatDateKey, formatDateLabel, buildImageUrl, isDataUrl } from '../../utils/chatUtils';
import { getProjectStorageData } from '../../apis/storageApi';
import { translateBatchWithUserLanguage, translateWithUserLanguage } from '../../apis/papagoApi';
import ChatBubble from './ChatBubble';
import ChatBubbleAI from './ChatBubbleAI';
import ChatField from './ChatField';
import ChatSidePanel from './ChatSidePanel';
import AIModal from './AIModal';
import './ChatRoom.css';
import ProjectImage from '../chatlist/ProjectImage';
import AccessError from '../../components/AccessError.jsx';

import translateIcon from '../../assets/translate.png';

// use global socket singleton
import { getSocket } from '../../socket/client';
// auth headers not required in test stage
import {
   getMessages as apiGetMessages,
   getMembers as apiGetMembers,
   ensureDirectChat as apiEnsureDirectChat,
   listMyProjects as apiListMyProjects,
   createCanvas as apiCreateCanvas,
   createScheduleAI,
   uploadImage,
} from '../../apis/chatApi';

const SOCKET_URL = 'https://dev.ssafy-playcon.co.kr/';
const MEDIA_BASE = import.meta.env.VITE_MEDIA_BASE_URL || SOCKET_URL;

const EMPTY_MESSAGES = [];

const ChatRoom = () => {
   const { showToast } = useContext(ToastContext);
   const { projectId } = useParams();
   const location = useLocation();
   const navigate = useNavigate();
   const isDirectId = typeof projectId === 'string' && projectId.startsWith('direct_');
   const pid = isDirectId ? null : Number(projectId);

   // State for real-time participants from API
   const [apiParticipants, setApiParticipants] = useState([]);
   const [membershipChecked, setMembershipChecked] = useState(false);
   const [isMember, setIsMember] = useState(false);

   // State for project images from API
   const [projectImages, setProjectImages] = useState([]);

   // User data
   const meId = useUserStore(s => s.me?.user_id);
   const profiles = useUserStore(s => s.profiles);
   const friends = useUserStore(s => s.friends);
   const myUserId = useMemo(() => meId ?? 1, [meId]);
   const numericMyUserId = useMemo(() => {
      const parsed = Number(myUserId);
      return Number.isFinite(parsed) ? parsed : null;
   }, [myUserId]);

   const isOwnMessage = useCallback(
      message => {
         if (!message) return false;
         const senderId = Number(message?.sender_id ?? message?.user?.user_id);
         return numericMyUserId != null && Number.isFinite(senderId) && senderId === numericMyUserId;
      },
      [numericMyUserId],
   );

   // Fetch project images from API
   useEffect(() => {
      if (pid && !isDirectId && myUserId) {
         const fetchProjectImages = async () => {
            try {
               const data = await getProjectStorageData(pid, myUserId);
               setProjectImages(data.items || []);
            } catch (e) {
               console.warn('[fetch project images error]', e);
               setProjectImages([]);
            }
         };
         fetchProjectImages();
      } else {
         setProjectImages([]);
      }
   }, [pid, isDirectId, myUserId]);

   // Fetch participants from API for project chats
   useEffect(() => {
      // DM 방은 멤버십 체크 대상 아님
      if (!pid || isDirectId) {
         setMembershipChecked(true);
         setIsMember(true);
         setApiParticipants([]);
         return;
      }

      let cancelled = false;
      (async () => {
         try {
            const data = await apiGetMembers(pid);
            const members = Array.isArray(data?.project_members) ? data.project_members : [];

            const mapped = members.map(m => {
               const user = m?.user || {};
               const uid = Number(user?.user_id);
               return {
                  id: uid,
                  name: user?.nickname || user?.name || '',
                  isOwner: String(m?.role || '') === 'OWNER',
                  avatarUrl: user?.profile_image || '',
                  profile_image: user?.profile_image || '',
                  role: m?.role || '',
               };
            });
            if (cancelled) return;
            setApiParticipants(mapped);
            // 멤버십 판정
            const myIdNum = Number(myUserId);
            const memberIds = mapped.map(p => Number(p.id)).filter(Number.isFinite);
            const included = memberIds.includes(myIdNum);
            setIsMember(included);
         } catch (e) {
            console.warn('[fetch participants error]', e);
            setApiParticipants([]);
            setIsMember(false);
         } finally {
            if (!cancelled) setMembershipChecked(true);
         }
      })();
      return () => {
         cancelled = true;
      };
   }, [pid, isDirectId, myUserId]);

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
   const translationPreferences = useChatStore(s => s.translationPreferences);
   const setTranslationPreference = useChatStore(s => s.setTranslationPreference);
   const headerTitle = location.state?.title || chat?.name || (pid ? `프로젝트 #${pid}` : '');
   // Robust DM detection: route-based OR chat metadata
   const isDMRoom = useMemo(() => {
      const byRoute = isDirectId || isDM;
      const byMeta = !!(chat?.is_private || String(chat?.chat_type) === 'direct');
      return byRoute || byMeta;
   }, [isDirectId, isDM, chat?.is_private, chat?.chat_type]);
   const [input, setInput] = useState('');
   const [menuOpen, setMenuOpen] = useState(false);
   const [selectedImage, setSelectedImage] = useState(null);
   const [messagesLoaded, setMessagesLoaded] = useState(false);
   const [hasMoreMessages, setHasMoreMessages] = useState(true);
   const [isLoadingMore, setIsLoadingMore] = useState(false);
   const [cursorInfo, setCursorInfo] = useState(null); // 커서 정보 저장
   const socketRef = useRef(null);
   const bodyRef = useRef(null);
   // AI 모달 상태
   const [aiOpen, setAiOpen] = useState(false);
   const [aiLoading, setAiLoading] = useState(false);
   const [aiError, setAiError] = useState(null);
   const [aiMessages, setAiMessages] = useState([]);
   const [aiSelected, setAiSelected] = useState(() => new Set());
   const [aiHasMore, setAiHasMore] = useState(true);
   const [aiCursorInfo, setAiCursorInfo] = useState(null);
   const [aiIsLoadingMore, setAiIsLoadingMore] = useState(false);
   const [translationEnabled, setTranslationEnabled] = useState(false);
   // (no pending queue needed when using project-based DM)

   const scrollToBottom = useCallback(() => {
      try {
         const el = bodyRef.current;
         if (!el) return;
         el.scrollTop = el.scrollHeight;
      } catch {
         /* ignore */
      }
   }, []);

   const scheduleTranslationApply = useCallback(cb => {
      if (typeof queueMicrotask === 'function') {
         queueMicrotask(cb);
      } else {
         setTimeout(cb, 0);
      }
   }, []);

   // 이미지 로딩을 기다린 후 스크롤을 맨 아래로 이동
   const scrollToBottomWithImages = useCallback(() => {
      try {
         const el = bodyRef.current;
         if (!el) return;

         // 이미지들이 모두 로드될 때까지 기다림
         const images = el.querySelectorAll('img');
         if (images.length === 0) {
            el.scrollTop = el.scrollHeight;
            return;
         }

         let loadedCount = 0;
         const totalImages = images.length;

         images.forEach(img => {
            if (img.complete) {
               loadedCount++;
            } else {
               img.addEventListener('load', () => {
                  loadedCount++;
                  if (loadedCount === totalImages) {
                     el.scrollTop = el.scrollHeight;
                  }
               });
               img.addEventListener('error', () => {
                  loadedCount++;
                  if (loadedCount === totalImages) {
                     el.scrollTop = el.scrollHeight;
                  }
               });
            }
         });

         // 이미지가 이미 모두 로드된 경우 즉시 스크롤
         if (loadedCount === totalImages) {
            el.scrollTop = el.scrollHeight;
         }
      } catch {
         /* ignore */
      }
   }, []);

   // 이전 메시지 로드 함수
   const loadMoreMessages = useCallback(async () => {
      console.log('[loadMoreMessages] called', {
         hasMoreMessages,
         isLoadingMore,
         isDM,
         pid,
         cursorInfo,
      });

      if (!hasMoreMessages || isLoadingMore || isDM || !isMember || !membershipChecked) return; // DM은 무한 스크롤에서 제외

      const project = Number(pid);
      if (!Number.isFinite(project)) {
         console.log('[loadMoreMessages] invalid project id', pid);
         return;
      }

      console.log('[loadMoreMessages] loading with cursor', cursorInfo);
      setIsLoadingMore(true);
      try {
         // 첫 로드가 아니면 커서 사용
         const cursorCreatedAt = cursorInfo?.createdAt;
         const cursorMessageId = cursorInfo?.messageId;

         const data = await apiGetMessages(project, cursorCreatedAt, cursorMessageId);
         console.log('[loadMoreMessages] API response', data);

         const list = Array.isArray(data?.messages) ? data.messages : [];
         console.log('[loadMoreMessages] messages count', list.length);

         if (list.length === 0) {
            console.log('[loadMoreMessages] no more messages');
            setHasMoreMessages(false);
         } else {
            // 기존 스크롤 위치 저장
            const scrollContainer = bodyRef.current;
            const scrollHeight = scrollContainer.scrollHeight;
            const scrollTop = scrollContainer.scrollTop;

            // 이전 메시지를 앞에 추가
            const state = useChatStore.getState();
            const normalized = list.map(m => {
               const userFromMsg = m.user;
               if (userFromMsg) {
                  try {
                     useUserStore.getState().cacheProfile(userFromMsg);
                  } catch {
                     // ignore caching errors
                  }
               }

               const normalizedMsg = {
                  message_id: m.message_id,
                  project_id: m.project_id,
                  sender_id: m.sender_id,
                  content: m.content,
                  message_type: m.message_type,
                  reply_to: m.reply_to,
                  is_deleted: m.is_deleted,
                  is_updated: m.is_updated,
                  created_at: m.created_at,
                  updated_at: m.updated_at,
                  canvas_id: m.canvas_id,
                  user: m.user,
                  media: m.media,
               };

               if (m?.message_type === 'IMAGE') {
                  const rawName = m?.media?.file_name || m?.media?.file_url || '';
                  const fileName = isDataUrl(rawName) ? '' : rawName;
                  const built = buildImageUrl(m?.sender_id, fileName, MEDIA_BASE);
                  const url =
                     built ||
                     (isDataUrl(m?.file_url) ? m.file_url : null) ||
                     (isDataUrl(m?.content) ? m.content : null);
                  return { ...normalizedMsg, file_url: url || '' };
               }
               return normalizedMsg;
            });

            // 기존 메시지와 새 메시지 병합
            const existingMessages = state.messages[pid] || [];
            const allMessages = [...normalized, ...existingMessages].sort(
               (a, b) => new Date(a.created_at) - new Date(b.created_at),
            );

            state.clearMessages(pid);
            allMessages.forEach(m => state.addMessage(pid, m));

            if (translationEnabled) {
               // 새로운 메시지들 바로 번역
               const messagesForTranslation = normalized
                  .filter(m => (m.message_type === 'TEXT' || m.message_type === 'SYSTEM') && m.content)
                  .filter(m => !isOwnMessage(m));
               const textMessages = messagesForTranslation.map(m => m.content);
               const textMessageIds = messagesForTranslation.map(m => Number(m.message_id));

               if (
                  textMessages.length > 0 &&
                  textMessageIds.length > 0 &&
                  textMessageIds.every(id => !isNaN(id) && id > 0)
               ) {
                  scheduleTranslationApply(async () => {
                     try {
                        const batchResult = await translateBatchWithUserLanguage(textMessages, 'auto', textMessageIds);
                        if (batchResult?.messages && Array.isArray(batchResult.messages)) {
                           batchResult.messages.forEach((translated, idx) => {
                              const originalMsg = allMessages.find(m => Number(m.message_id) === textMessageIds[idx]);
                              if (originalMsg) {
                                 scheduleTranslationApply(() => {
                                    state.setTranslation(pid, originalMsg.message_id, translated);
                                    state.updateMessage(pid, originalMsg.message_id, {
                                       translatedText: translated,
                                    });
                                 });
                              }
                           });
                        }
                     } catch (e) {
                        console.warn('[batch translate error]', e);
                        showToast('번역 중 오류가 발생했습니다.');
                     }
                  });
               }
            }

            // 다음 커서 정보 설정 (가장 오래된 메시지)
            const oldestMessage = normalized[0];
            if (oldestMessage) {
               setCursorInfo({
                  createdAt: oldestMessage.created_at,
                  messageId: oldestMessage.message_id,
               });
            }

            // 20개 미만이면 더 이상 메시지 없음
            if (list.length < 20) {
               setHasMoreMessages(false);
            }

            // 스크롤 위치 조정
            setTimeout(() => {
               const newScrollHeight = scrollContainer.scrollHeight;
               const heightDiff = newScrollHeight - scrollHeight;
               scrollContainer.scrollTop = scrollTop + heightDiff;
            }, 0);
         }
      } catch (e) {
         console.error('[load more messages error]', e);
         showToast('이전 메시지를 불러올 수 없습니다.');
      } finally {
         setIsLoadingMore(false);
      }
   }, [
      hasMoreMessages,
      isLoadingMore,
      isDM,
      pid,
      cursorInfo,
      showToast,
      isMember,
      membershipChecked,
      scheduleTranslationApply,
      isOwnMessage,
      translationEnabled,
   ]);

   // 스크롤 이벤트 핸들러
   const handleScroll = useCallback(() => {
      const container = bodyRef.current;
      if (!container) return;
      if (!membershipChecked || !isMember) return;

      console.log('[handleScroll]', {
         scrollTop: container.scrollTop,
         isLoadingMore,
         hasMoreMessages,
         isDM,
      });

      if (isLoadingMore || !hasMoreMessages || isDM) return;

      // 맨 위에 도달했는지 확인 (100px 이내)
      if (container.scrollTop <= 100) {
         console.log('[handleScroll] triggering loadMoreMessages');
         loadMoreMessages();
      }
   }, [isLoadingMore, hasMoreMessages, isDM, loadMoreMessages, membershipChecked, isMember]);

   const resolveById = useCallback(
      uidRaw => {
         const uid = uidRaw == null ? null : Number(uidRaw);
         if (uid == null || isNaN(uid)) return null;
         return profiles?.[uid] || friends?.find?.(f => Number(f.user_id) === uid) || null;
      },
      [profiles, friends],
   );

   const resolveByName = useCallback(
      n => {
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
      },
      [profiles, friends],
   );

   // Messages snapshot for participants calculation only (uses route-derived key)
   const routeKey = isDirectId ? String(projectId) : String(pid || '');
   const messagesForParticipants = useChatStore(s => {
      const key = routeKey;
      return key && s.messages[key] ? s.messages[key] : EMPTY_MESSAGES;
   });

   const participants = useMemo(() => {
      if (chat?.is_private) {
         // is_private가 true이면 DM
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
         // Get my profile from authStore (has full user data)
         const myProfile = useAuthStore.getState().user;
         const myProfileCache = useUserStore.getState().profiles[myUserId];
         const meEntry = {
            id: Number(myUserId),
            name: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || '나',
            nickname: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || '나',
            isOwner: true,
            avatarUrl: myProfile?.profile_image || myProfileCache?.profile_image || '',
            profile_image: myProfile?.profile_image || myProfileCache?.profile_image || '',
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
      // Project: use API participants for real-time data, fallback to chat participants
      const base =
         apiParticipants.length > 0 ? apiParticipants : Array.isArray(chat?.participants) ? chat.participants : [];

      // 디버깅: 참여자 목록 확인
      console.log(`[ChatRoom] Participants for project ${projectId}:`, {
         chat_participants: chat?.participants,
         apiParticipants,
         base,
         chat_id: chat?.id,
      });

      const out = base.map(p => {
         const uid = Number(p.user_id ?? p.id);
         const nm = p.nickname || p.name || '';
         const img = p.profile_image || p.avatarUrl || '';
         return {
            id: uid,
            name: nm,
            nickname: nm,
            isOwner: String(p.role || '') === 'OWNER',
            avatarUrl: img,
            profile_image: img,
         };
      });
      const hasMe = out.some(u => Number(u.id) === Number(myUserId));
      if (!hasMe) {
         // Get my profile from authStore (has full user data)
         const myProfile = useAuthStore.getState().user;
         const myProfileCache = useUserStore.getState().profiles[myUserId];
         out.unshift({
            id: Number(myUserId),
            name: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || '나',
            nickname: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || '나',
            isOwner: true,
            avatarUrl: myProfile?.profile_image || myProfileCache?.profile_image || '',
            profile_image: myProfile?.profile_image || myProfileCache?.profile_image || '',
         });
      }
      return out;
   }, [
      chat?.is_private,
      apiParticipants,
      chat?.participants,
      myUserId,
      location.state?.counterpart,
      headerTitle,
      messagesForParticipants,
      chat?.id,
      projectId,
      resolveById,
      resolveByName,
   ]);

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

   const translationPrefKey = useMemo(() => {
      if (roomKey) return String(roomKey);
      if (pid != null && !Number.isNaN(pid)) return String(pid);
      return null;
   }, [roomKey, pid]);

   useEffect(() => {
      if (!translationPrefKey) {
         setTranslationEnabled(false);
         return;
      }
      const stored = translationPreferences?.[translationPrefKey];
      setTranslationEnabled(Boolean(stored));
   }, [translationPrefKey, translationPreferences]);

   const toggleTranslation = useCallback(() => {
      setTranslationEnabled(prev => {
         const next = !prev;
         if (translationPrefKey) {
            setTranslationPreference(translationPrefKey, next);
         }
         return next;
      });
   }, [translationPrefKey, setTranslationPreference]);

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
      (async () => {
         try {
            const st = useChatStore.getState();
            const myId = Number(myUserId);
            const otherId = Number(parsedCounterpartId);
            const resolve = uid => profiles?.[uid] || friends?.find?.(f => Number(f.user_id) === uid) || {};
            const meProfile = resolve(myId);
            const mePart = meProfile
               ? {
                    user_id: myId,
                    id: myId,
                    name: meProfile.name,
                    nickname: meProfile.nickname,
                    profile_image: meProfile.profile_image,
                 }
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
            console.warn('[dm project ensure failed]', e);
            // Fallback: discover existing DM project by listing and checking members
            try {
               const listData = await apiListMyProjects(Number(myUserId));
               const projects = Array.isArray(listData?.projects) ? listData.projects : [];
               for (const p of projects) {
                  if (String(p?.chat_type) !== 'direct') continue;
                  const mData = await apiGetMembers(Number(p.project_id));
                  const members = Array.isArray(mData?.project_members) ? mData.project_members : [];
                  const hasFriend = members.some(m => Number(m?.user?.user_id) === Number(parsedCounterpartId));
                  const hasMe = members.some(m => Number(m?.user?.user_id) === Number(myUserId));
                  if (hasFriend && hasMe) {
                     setDmProjectId(Number(p.project_id));
                     break;
                  }
               }
               showToast('DM 방을 찾지 못했습니다.');
            } catch (fallbackError) {
               console.warn('[DM fallback error]', fallbackError);
            }
         }
      })();
   }, [isDM, parsedCounterpartId, myUserId, showToast, chat, dmRoom, friends, headerTitle, profiles]);

   const renderItems = useMemo(() => {
      const items = [];
      let lastDay = null;
      // Build a map for quick lookup of stored images by message_id (using project API)
      const imgMap = new Map();
      for (const it of Array.isArray(projectImages) ? projectImages : []) {
         if (it && it.id != null) imgMap.set(Number(it.id), it);
      }
      // 메시지를 정순으로 처리 (오래된 메시지가 위에, 최신 메시지가 아래에 오도록)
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
               for (const it of Array.isArray(projectImages) ? projectImages : []) {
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
               msg = {
                  ...m,
                  content: rec.dataUrl,
                  file_url: rec.file_url || rec.dataUrl,
               };
            }
         }
         items.push({ type: 'msg', key: m.message_id, msg });
      }
      return items;
   }, [messages, projectImages, pid]);

   // socket.io lifecycle effect (depend only on room identity)
   useEffect(() => {
      // 멤버십 확인 전에는 아무 것도 하지 않음
      if (!membershipChecked) return;
      if (!isMember) return; // 멤버가 아니면 초기화 생략
      // 이미지 로딩을 고려하여 스크롤
      setTimeout(() => scrollToBottomWithImages(), 100);
   }, [messagesLoaded, scrollToBottomWithImages, isMember, membershipChecked]);

   // ResizeObserver를 사용해 채팅방 높이 변화 감지
   useEffect(() => {
      if (!messagesLoaded || !bodyRef.current) return;

      const element = bodyRef.current; // ref 값을 변수에 복사

      const resizeObserver = new ResizeObserver(() => {
         // 메시지가 추가되었을 때만 맨 아래로 스크롤
         const el = bodyRef.current;
         if (el && el.scrollTop + el.clientHeight >= el.scrollHeight - 100) {
            scrollToBottomWithImages();
         }
      });

      resizeObserver.observe(element);

      return () => {
         if (element) {
            resizeObserver.unobserve(element);
         }
      };
   }, [messagesLoaded, scrollToBottomWithImages]);

   // (removed periodic REST polling; rely on socket events and initial load)

   // Ensure DM has a backing numeric project_id (create or reuse existing)
   useEffect(() => {
      if (!isDM) return;
      if (!parsedCounterpartId) return;
      (async () => {
         try {
            const data = await apiEnsureDirectChat(Number(myUserId), Number(parsedCounterpartId));
            const proj = Number(data?.project_id);
            if (Number.isFinite(proj)) {
               setDmProjectId(proj);
               return;
            }
         } catch (e) {
            console.warn('[dm project ensure failed]', e);
            // Fallback: discover existing DM project by listing and checking members
            const listData = await apiListMyProjects(Number(myUserId));
            const projects = Array.isArray(listData?.projects) ? listData.projects : [];
            for (const p of projects) {
               if (String(p?.chat_type) !== 'direct') continue;
               const mData = await apiGetMembers(Number(p.project_id));
               const members = Array.isArray(mData?.project_members) ? mData.project_members : [];
               const hasFriend = members.some(m => Number(m?.user?.user_id) === Number(parsedCounterpartId));
               const hasMe = members.some(m => Number(m?.user?.user_id) === Number(myUserId));
               if (hasFriend && hasMe) {
                  setDmProjectId(Number(p.project_id));
                  break;
               }
            }
            showToast('DM 방을 찾지 못했습니다.');
         }
      })();
   }, [isDM, parsedCounterpartId, myUserId, showToast]);

   // socket.io lifecycle effect (depend only on room identity)
   useEffect(() => {
      // 멤버십 확인 전에는 아무 것도 하지 않음
      if (!membershipChecked) return;
      if (!isMember) return; // 멤버가 아니면 초기화 생략

      // Set messages loaded to true for initial scroll
      setMessagesLoaded(true);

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
               const data = await apiGetMessages(pid);
               const list = Array.isArray(data?.messages) ? data.messages : [];

               // 커서 기반 페이지네이션 상태 초기화
               setHasMoreMessages(list.length === 20); // 20개 미만이면 더 이상 메시지 없음

               // 첫 로드 후 커서 정보 설정 (가장 오래된 메시지)
               if (list.length > 0) {
                  const oldestMessage = list[0]; // 백엔드가 reverse()해서 오래된 순서로 정렬하므로 첫 번째가 가장 오래된 메시지
                  setCursorInfo({
                     createdAt: oldestMessage.created_at,
                     messageId: oldestMessage.message_id,
                  });
               } else {
                  setCursorInfo(null);
               }

               const normalized = list.map(m => {
                  // 백엔드 응답의 user 객체에서 정보 가져오기
                  const userFromMsg = m.user;
                  if (userFromMsg) {
                     // userStore에 사용자 정보 캐싱
                     try {
                        useUserStore.getState().cacheProfile(userFromMsg);
                     } catch {
                        // ignore caching errors
                     }
                  }

                  const normalizedMsg = {
                     message_id: m.message_id,
                     project_id: m.project_id,
                     sender_id: m.sender_id,
                     content: m.content,
                     message_type: m.message_type,
                     reply_to: m.reply_to,
                     is_deleted: m.is_deleted,
                     is_updated: m.is_updated,
                     created_at: m.created_at,
                     updated_at: m.updated_at,
                     canvas_id: m.canvas_id,
                     user: m.user,
                     media: m.media,
                  };

                  if (m?.message_type === 'IMAGE') {
                     const rawName = m?.media?.file_name || m?.media?.file_url || '';
                     const fileName = isDataUrl(rawName) ? '' : rawName;
                     const built = buildImageUrl(m?.sender_id, fileName, MEDIA_BASE);
                     const url =
                        built ||
                        (isDataUrl(m?.file_url) ? m.file_url : null) ||
                        (isDataUrl(m?.content) ? m.content : null);
                     return { ...normalizedMsg, file_url: url || '' };
                  }
                  return normalizedMsg;
               });
               const state = useChatStore.getState();

               // 채팅방 메시지 초기화 후 서버 메시지로 교체
               state.clearMessages(pid);
               // message_id 기준으로 정렬하여 추가
               const sortedMessages = [...normalized].sort((a, b) => Number(a.message_id) - Number(b.message_id));
               sortedMessages.forEach(m => state.addMessage(pid, m));

               // 기존 번역 결과 적용
               sortedMessages.forEach(m => {
                  if (state.hasTranslation(pid, m.message_id)) {
                     state.applyTranslation(pid, m.message_id);
                  }
               });

               // 지연된 배치 번역 요청 (텍스트 및 시스템 메시지만)
               if (translationEnabled) {
                  setTimeout(() => {
                     const state = useChatStore.getState();
                     const messagesForTranslation = sortedMessages
                        .filter(
                           m =>
                              (m.message_type === 'TEXT' || m.message_type === 'SYSTEM') &&
                              m.content &&
                              typeof m.content === 'string',
                        )
                        .filter(m => !state.hasTranslation(pid, m.message_id))
                        .filter(m => !isOwnMessage(m));
                     const textMessages = messagesForTranslation.map(m => m.content);
                     const textMessageIds = messagesForTranslation.map(m => Number(m.message_id));
                     console.log('[batch translate debug]', {
                        textCount: textMessages.length,
                        idsCount: textMessageIds.length,
                        sampleIds: textMessageIds.slice(0, 5),
                        allValid: textMessageIds.every(id => !isNaN(id) && id > 0),
                     });
                     if (
                        textMessages.length > 0 &&
                        textMessageIds.length > 0 &&
                        textMessageIds.every(id => !isNaN(id) && id > 0)
                     ) {
                        scheduleTranslationApply(async () => {
                           try {
                              const batchResult = await translateBatchWithUserLanguage(
                                 textMessages,
                                 'auto',
                                 textMessageIds,
                              );
                              if (batchResult?.messages && Array.isArray(batchResult.messages)) {
                                 batchResult.messages.forEach((translated, idx) => {
                                    const originalMsg = sortedMessages.find(
                                       m => Number(m.message_id) === textMessageIds[idx],
                                    );
                                    if (originalMsg) {
                                       scheduleTranslationApply(() => {
                                          state.setTranslation(pid, originalMsg.message_id, translated);
                                          state.updateMessage(pid, originalMsg.message_id, {
                                             translatedText: translated,
                                          });
                                       });
                                    }
                                 });
                              }
                           } catch (e) {
                              console.warn('[batch translate error]', e);
                              showToast('번역 중 오류가 발생했습니다.');
                           }
                        });
                     }
                  }, 300); // 300ms 지연으로 자연스러운 렌더링
               }
            } catch (e) {
               console.error('[init messages http error]', e);
               console.error('Error details:', {
                  message: e?.message,
                  status: e?.response?.status,
                  statusText: e?.response?.statusText,
                  data: e?.response?.data,
                  config: e?.config,
               });
               // 임시로 에러만 표시하고 계속 진행
               showToast('채팅 기록을 불러올 수 없습니다. 새로운 메시지부터 표시됩니다.');
               // 에러가 발생해도 채팅방은 계속 사용할 수 있도록 함
            }
            try {
               const data2 = await apiGetMembers(pid);
               const members = Array.isArray(data2?.project_members) ? data2.project_members : [];
               const mapped = members.map(m => {
                  const user = m?.user || {};
                  const uid = Number(user?.user_id);

                  // userStore에 사용자 정보 캐싱
                  if (user && uid) {
                     try {
                        useUserStore.getState().cacheProfile(user);
                     } catch {
                        // ignore caching errors
                     }
                  }

                  return {
                     user_id: uid,
                     role: m?.role,
                     nickname: user?.nickname || user?.name || '',
                     name: user?.name || user?.nickname || '',
                     profile_image: user?.profile_image || '',
                  };
               });
               useChatStore.getState().setChatParticipants?.(pid, mapped);
            } catch (e) {
               console.warn('[init members error]', e);
            }
            // Set messages loaded after all data is loaded
            setMessagesLoaded(true);
         })();
      }
      // attach to global socket for room join only
      const socket = getSocket();
      if (!socket) return;
      socketRef.current = socket;

      // Minimal diagnostics
      console.log('[chatroom] mount', {
         roomKey,
         isDM,
         connected: socket.connected,
      });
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
            const url = buildImageUrl(data?.user_id, data?.content, MEDIA_BASE) || data?.file_url || data?.content;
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
            console.log('[WebSocket chat_message received]', data);
            if (!data) return;
            if (data.room_id != null) return; // let global handler process
            const key = String(roomKey || pid);
            if (!key) return;
            const url =
               data.message_type === 'IMAGE'
                  ? isDataUrl(data.content)
                     ? data.content
                     : buildImageUrl(data.user_id, data.content, MEDIA_BASE) || data.file_url || data.content
                  : data.content;
            const normalized = {
               message_id: data?.message_id || data?.id || Date.now(),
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

            // 신규 메시지 단건 번역 (텍스트 또는 시스템 메시지만)
            if (
               (normalized.message_type === 'TEXT' || normalized.message_type === 'SYSTEM') &&
               normalized.content &&
               typeof normalized.content === 'string'
            ) {
               if (!translationEnabled) {
                  return;
               }
               if (isOwnMessage(normalized)) {
                  return;
               }
               console.log('[starting single translation]', {
                  content: normalized.content,
                  messageType: normalized.message_type,
                  messageId: normalized.message_id,
               });
               (async () => {
                  try {
                     const translated = await translateWithUserLanguage(normalized.content);
                     console.log('[translation response]', translated);
                     if (translated?.message && translated?.text) {
                        // text와 message가 다를 경우에만 번역 적용
                        if (translated.text !== translated.message) {
                           // 먼저 현재 메시지에 번역을 적용
                           scheduleTranslationApply(() => {
                              st.setTranslation(key, normalized.message_id, translated.message);
                              st.applyTranslation(key, normalized.message_id);
                           });

                           // Response의 text와 일치하는 모든 메시지에도 번역 적용
                           const targetMessages =
                              st.messages[key]?.filter(
                                 m => typeof m.content === 'string' && m.content.trim() === translated.text.trim(),
                              ) || [];

                           console.log('[found messages to translate]', {
                              count: targetMessages.length,
                              searchText: translated.text,
                              translateTo: translated.message,
                           });

                           targetMessages.forEach(targetMessage => {
                              if (targetMessage.message_id === normalized.message_id) return;
                              scheduleTranslationApply(() => {
                                 st.setTranslation(key, targetMessage.message_id, translated.message);
                                 st.applyTranslation(key, targetMessage.message_id);
                              });
                           });
                        } else {
                           console.log('[translation skipped - text and message are identical]', translated.text);
                        }
                     }
                  } catch (e) {
                     console.warn('[single translate error]', e);
                  }
               })();
            }
         } catch (e) {
            console.warn('[local chat_message handler error]', e);
         }
      };
      socket.on('chat_message', onChatMessage);

      const userInfo = {
         user_id: Number(myUserId),
         name: '나',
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
   }, [
      roomKey,
      isDM,
      pid,
      dmProjectId,
      myUserId,
      navigate,
      showToast,
      membershipChecked,
      isMember,
      scheduleTranslationApply,
      isOwnMessage,
      translationEnabled,
   ]);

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
            const data = await apiCreateCanvas({
               userId: Number(myUserId),
               mediaId: Number(mediaId),
               projectId: Number(project),
            });
            const newCanvasId = Number(data?.canvas_id ?? data?.canvas?.canvas_id ?? data?.canvas_room?.canvas_id);
            if (Number.isFinite(newCanvasId)) {
               console.log('[nav] to new canvas', newCanvasId);
               navigate(`/canvas/${newCanvasId}`);
               return;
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
      // Ensure view moves to the latest message
      scrollToBottom();
      setTimeout(() => scrollToBottomWithImages(), 100);
   };

   // AI 모달: 열기 및 첫 페이지 메시지 로드
   const openAiModal = async () => {
      try {
         setAiError(null);
         const project = isDM ? Number(dmProjectId) : Number(pid);
         if (!Number.isFinite(project)) {
            showToast('방 정보가 준비되지 않았습니다.');
            return;
         }

         setAiOpen(true);
         setAiLoading(true);

         const data = await apiGetMessages(project);
         const list = Array.isArray(data?.messages) ? data.messages : [];

         setAiMessages(list);
         setAiSelected(new Set());

         // 커서 기반 페이지네이션 상태 초기화
         setAiHasMore(list.length === 20);
         if (list.length > 0) {
            const oldestMessage = list[0];
            setAiCursorInfo({
               createdAt: oldestMessage.created_at,
               messageId: oldestMessage.message_id,
            });
         } else {
            setAiCursorInfo(null);
         }
      } catch (e) {
         console.warn('[ai modal load messages error]', e);
         setAiError('메시지 불러오기에 실패했습니다.');
      } finally {
         setAiLoading(false);
      }
   };

   // AI 모달: 이전 메시지 더 불러오기
   const loadMoreAiMessages = useCallback(async () => {
      try {
         if (!aiHasMore || aiIsLoadingMore) return;

         const project = isDM ? Number(dmProjectId) : Number(pid);
         if (!Number.isFinite(project)) {
            showToast('방 정보가 준비되지 않았습니다.');
            return;
         }

         const cursorCreatedAt = aiCursorInfo?.createdAt;
         const cursorMessageId = aiCursorInfo?.messageId;

         setAiIsLoadingMore(true);
         const data = await apiGetMessages(project, cursorCreatedAt, cursorMessageId);
         const list = Array.isArray(data?.messages) ? data.messages : [];

         if (list.length === 0) {
            setAiHasMore(false);
            return;
         }

         setAiMessages(prev => {
            const merged = [...list, ...prev];
            const seen = new Set();
            return merged.filter(m => {
               const id = m?.message_id;
               if (id == null) return true;
               if (seen.has(id)) return false;
               seen.add(id);
               return true;
            });
         });

         const oldestMessage = list[0];
         if (oldestMessage) {
            setAiCursorInfo({
               createdAt: oldestMessage.created_at,
               messageId: oldestMessage.message_id,
            });
         }

         if (list.length < 20) {
            setAiHasMore(false);
         }
      } catch (e) {
         console.warn('[ai modal load more messages error]', e);
         showToast('이전 메시지를 불러올 수 없습니다.');
      } finally {
         setAiIsLoadingMore(false);
      }
   }, [aiHasMore, aiIsLoadingMore, aiCursorInfo, isDM, dmProjectId, pid, showToast]);

   // AI 모달: 메시지 선택 토글
   const toggleSelectMsg = mid => {
      setAiSelected(prev => {
         const next = new Set(prev);
         if (next.has(mid)) next.delete(mid);
         else next.add(mid);
         return next;
      });
   };

   // AI 모달: 선택 메시지 전송
   const submitAiSchedule = async () => {
      try {
         const project = isDM ? Number(dmProjectId) : Number(pid);
         if (!Number.isFinite(project)) {
            showToast('방 정보가 준비되지 않았습니다.');
            return;
         }
         const selectedInOrder = aiMessages.filter(m => aiSelected.has(m.message_id));
         if (selectedInOrder.length === 0) {
            showToast('메시지를 선택해주세요.');
            return;
         }
         const payload = {
            project_id: Number(project),
            user_id: Number(myUserId),
            dialogue: selectedInOrder.map(m => ({
               sender_id: Number(m.sender_id),
               content: String(m.content ?? ''),
               created_at: String(m.created_at ?? m.updated_at ?? new Date().toISOString()),
            })),
         };

         // 즉시 모달 닫기
         setAiOpen(false);
         setAiLoading(false);

         // 요청 토스트 표시
         showToast('일정 생성 요청', 1500);

         // AI 일정 생성 요청 및 응답 처리
         const response = await createScheduleAI(payload);

         // 서버 응답 메시지에 따라 토스트 메시지 결정
         let toastMessage = 'AI 일정 생성이 완료되었습니다.';

         if (response?.message) {
            const serverMessage = response.message.toLowerCase();

            if (
               serverMessage.includes('요청 실패') ||
               serverMessage.includes('실패') ||
               serverMessage.includes('error')
            ) {
               toastMessage = '일정 추가 요청이 실패하였습니다.';
            } else if (
               serverMessage.includes('llm 처리가 완료') ||
               serverMessage.includes('완료') ||
               serverMessage.includes('complete')
            ) {
               toastMessage = '일정 생성이 완료되었습니다.';
            } else {
               // 기타 응답 메시지는 그대로 사용
               toastMessage = response.message;
            }
         }

         showToast(toastMessage, 3000);
      } catch (e) {
         console.warn('[schedule_ai error]', e);
         // 에러 발생 시에도 모달은 닫고 에러 메시지 토스트 표시
         setAiOpen(false);
         setAiLoading(false);

         // 에러 응답 메시지 확인
         let errorMessage = 'AI 일정 생성에 실패했습니다.';
         const errorResponse = e?.response?.data?.message || e?.message;

         if (errorResponse) {
            const serverError = errorResponse.toLowerCase();
            if (serverError.includes('요청 실패') || serverError.includes('실패') || serverError.includes('error')) {
               errorMessage = '일정 추가 요청이 실패하였습니다.';
            }
         }

         showToast(errorMessage, 3000);
      }
   };

   const handleSendImage = async (dataUrl, file) => {
      if (!file || !socketRef.current) return;

      const uploaderId = Number(myUserId);
      if (!Number.isFinite(uploaderId)) {
         showToast('사용자 정보를 확인할 수 없습니다.');
         return;
      }

      const projectIdForUpload = isDM ? Number(dmProjectId) : Number(pid);
      if (!Number.isFinite(projectIdForUpload)) {
         showToast('방 정보가 준비되지 않았습니다. 잠시 후 다시 시도해주세요.');
         return;
      }

      const room = isDM ? String(dmProjectId) : String(roomKey || pid);
      if (!room) {
         showToast('방 정보가 준비되지 않았습니다.');
         return;
      }

      const fileSizeMB = file.size / (1024 * 1024);
      if (fileSizeMB > 10) {
         showToast('이미지 파일이 너무 큽니다. 10MB 이하의 이미지를 사용해주세요.');
         return;
      }

      if (!socketRef.current?.connected) {
         showToast('연결이 끊겼습니다. 잠시 후 다시 시도해주세요.');
         return;
      }

      const originalExt = file.name?.split('.')?.pop?.() || '';
      const normalizedOriginalExt = originalExt.toLowerCase();

      try {
         showToast('이미지 업로드 중...');
         const response = await uploadImage(file, projectIdForUpload, uploaderId);
         const fileNameFromResponse = response?.file_name || file.name;
         const fileUrlFromResponse = response?.file_url || '';
         if (!fileNameFromResponse || !fileUrlFromResponse) {
            showToast('이미지 업로드 응답이 유효하지 않습니다.');
            return;
         }

         const normalizedFileUrl = fileUrlFromResponse.startsWith('/')
            ? fileUrlFromResponse.slice(1)
            : fileUrlFromResponse;
         const extensionFromResponse = fileNameFromResponse.split('.').pop()?.toLowerCase() || '';
         const fileExtension = extensionFromResponse || normalizedOriginalExt || 'png';

         socketRef.current.emit('send_message', {
            room,
            message_data: {
               message_type: 'IMAGE',
               file_url: normalizedFileUrl,
               file_name: fileNameFromResponse,
               file_extension: fileExtension,
            },
         });

         // Optimistic add for IMAGE (미리보기 유지)
         if (dataUrl) {
            try {
               const now = new Date().toISOString();
               useChatStore.getState().addMessage(roomKey || pid, {
                  message_id: `temp_${Date.now()}`,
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
            setTimeout(() => scrollToBottomWithImages(), 100);
         }
      } catch (e) {
         console.warn('[image upload error]', e);
         showToast('이미지 업로드에 실패했습니다. 다시 시도해주세요.');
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
      return <AccessError />;
   }
   // 멤버십 확인 중 로딩 표시(선택)
   if (!membershipChecked) {
      return (
         <div className="chatroom" style={{ padding: 24, textAlign: 'center', color: '#666' }}>
            방 접근 권한 확인 중…
         </div>
      );
   }
   // 멤버가 아니면 접근 차단 화면
   if (!isDM && membershipChecked && !isMember) {
      return <AccessError />;
   }

   return (
      <div className="chatroom">
         <div className="chatroom__header">
            <Link
               to="/chatlist"
               aria-label="back"
               className="chatroom__back"
               onClick={() => {
                  try {
                     useChatStore.getState().setChatListOpen(true);
                  } catch {
                     /* ignore */
                  }
               }}>
               ←
            </Link>
            <div className="chatroom__header-info">
               <div className="chatroom__avatar">
                  <ProjectImage
                     type={chat?.is_private ? 'dm' : 'project'}
                     name={headerTitle}
                     myUserId={numericMyUserId}
                     participants={
                        Array.isArray(participants)
                           ? participants.map(p => ({
                                user_id: p.id,
                                id: p.id,
                                name: p.name,
                                nickname: p.nickname,
                                profile_image: p.profile_image || p.avatarUrl || '',
                             }))
                           : []
                     }
                     profile_images={Array.isArray(chat?.profile_images) ? chat.profile_images : []}
                     size={36}
                  />
               </div>
               <div className="chatroom__title-wrap">
                  <div className="chatroom__title-text">{headerTitle}</div>
                  <div className="chatroom__subtitle">
                     {participants && participants.length > 0 ? participants.map(p => p.name).join(', ') : ''}
                  </div>
               </div>
            </div>
            <div className="chatroom__header-actions">
               <div className="chatroom__translate-toggle">
                  <img src={translateIcon} alt="translate" style={{ width: 24, height: 24 }} />
                  <button
                     type="button"
                     aria-label="toggle translation"
                     className={`toggle-switch${translationEnabled ? ' toggle-switch--on' : ''}`}
                     onClick={toggleTranslation}>
                     <span className="toggle-switch__slider" />
                  </button>
               </div>
               <button aria-label="menu" onClick={() => setMenuOpen(v => !v)} className="chatroom__menu">
                  ≡
               </button>
            </div>
            <ChatSidePanel
               open={menuOpen}
               myUserId={myUserId}
               participants={participants}
               onClose={() => setMenuOpen(false)}
               projectId={isDMRoom ? dmProjectId : pid}
               isDirectMessage={isDMRoom}
               projectImages={projectImages}
            />
         </div>

         <div className="chatroom__body" ref={bodyRef} onScroll={handleScroll}>
            {isLoadingMore && (
               <div style={{ textAlign: 'center', padding: '0.625rem', color: '#666' }}>
                  이전 메시지를 불러오는 중...
               </div>
            )}
            {renderItems.map(it =>
               it.type === 'sep' ? (
                  <div key={it.key} className="chatroom__date-sep">
                     <span className="chatroom__date-sep-label">{it.label}</span>
                  </div>
               ) : (
                  (() => {
                     const sid = Number(it.msg.sender_id);
                     // 백엔드 응답의 user 객체에서 정보 가져오기
                     const userFromMsg = it.msg?.user;
                     const prof =
                        userFromMsg || profiles?.[sid] || friends?.find?.(f => Number(f.user_id) === sid) || {};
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
               onOpenAi={openAiModal}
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
                     boxShadow: '0 0.5rem 1.5rem rgba(0,0,0,0.6)',
                  }}
                  onClick={e => e.stopPropagation()}
               />
            </div>
         )}
         <AIModal
            aiOpen={aiOpen}
            aiLoading={aiLoading}
            aiError={aiError}
            aiMessages={aiMessages}
            aiSelected={aiSelected}
            myUserId={myUserId}
            profiles={profiles}
            friends={friends}
            aiHasMore={aiHasMore}
            aiIsLoadingMore={aiIsLoadingMore}
            onLoadMore={loadMoreAiMessages}
            onToggleSelectMsg={toggleSelectMsg}
            onClose={() => setAiOpen(false)}
            onSubmit={submitAiSchedule}
            onOpenImage={openImage}
         />
      </div>
   );
};

export default ChatRoom;
