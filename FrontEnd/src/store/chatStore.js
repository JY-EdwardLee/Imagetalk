import { create } from 'zustand';
import { buildImageUrl, isDataUrl } from '../utils/chatUtils.js';

const TRANSLATION_PREF_KEY = 'chat_translation_preferences';

const loadTranslationPreferences = () => {
   if (typeof window === 'undefined' || !window?.localStorage) return {};
   try {
      const raw = localStorage.getItem(TRANSLATION_PREF_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object') return {};
      const normalized = {};
      for (const key of Object.keys(parsed)) {
         normalized[String(key)] = Boolean(parsed[key]);
      }
      return normalized;
   } catch {
      return {};
   }
};

const persistTranslationPreferences = prefs => {
   if (typeof window === 'undefined' || !window?.localStorage) return;
   try {
      localStorage.setItem(TRANSLATION_PREF_KEY, JSON.stringify(prefs ?? {}));
   } catch {
      /* ignore */
   }
};

// 미디어 베이스 URL
const MEDIA_BASE = import.meta.env.VITE_MEDIA_BASE_URL;

export const useChatStore = create((set, get) => ({
   // 채팅 목록: 백엔드 데이터만 사용
   chats: [],
   // 프로젝트별 메시지 저장소: { [projectId]: Message[] }
   messages: {},
   // 프로젝트별 번역 결과 저장소: { [projectId]: Map<messageId, translatedText> }
   translations: {},
   // 채팅방별 번역 설정 저장소: { [projectId]: boolean }
   translationPreferences: loadTranslationPreferences(),
   // 보관함 이미지 저장소 (API 기반으로 변경)
   storageImages: [],
   bookmarkedIds: new Set(), // 북마크된 media_id 집합
   storageLoading: false, // 로딩 상태
   storageError: null, // 에러 상태
   // 채팅방 리스트 표시 여부
   chatListOpen: true,
   toggleChatList: () => set(state => ({ chatListOpen: !state.chatListOpen })),
   setChatListOpen: open => set({ chatListOpen: open }),
   // 채팅방 리스트 스크롤 위치 (좌측 리스트 유지용)
   chatListScrollTop: 0,
   setChatListScrollTop: y => set({ chatListScrollTop: Number(y) || 0 }),

   // 프로젝트(채널) 추가. 백엔드 연동 시 제거 예정
   addProjectChat: ({ name, id }) => {
      if (!name) return null;
      const { chats } = get();
      const exist = chats.find(c => c.type === 'project' && c.name === name);
      if (exist) return exist;

      const newItem = {
         id: id || Date.now(),
         type: 'project',
         name,
         lastMessage: '',
         lastTime: '',
         lastTs: 0,
         unread: 0,
      };
      const next = [...chats, newItem];
      set({ chats: next });
      return newItem;
   },

   ensureProjectChat: (name, id) => {
      const { chats } = get();
      const exist = chats.find(c => c.type === 'project' && c.name === name);
      if (exist) return exist;
      return get().addProjectChat({ name, id });
   },

   // 추후 DM 타입도 사용할 경우를 대비해 준비
   addDMChat: ({ name, id, participants }) => {
      if (!name) return null;
      const { chats } = get();
      const exist = chats.find(c => c.type === 'dm' && c.name === name);
      if (exist) return exist;
      const newItem = {
         id: id || Date.now(),
         type: 'dm',
         name,
         lastMessage: '',
         lastTime: '',
         lastTs: 0,
         unread: 0,
         participants: Array.isArray(participants) ? participants : undefined,
      };
      const next = [...chats, newItem];
      set({ chats: next });
      return newItem;
   },

   ensureDMChat: (name, id, participants) => {
      const { chats } = get();
      const exist = chats.find(c => c.type === 'dm' && c.name === name);
      if (exist) return exist;
      return get().addDMChat({ name, id, participants });
   },

   // Set or update participants for a given chat item
   setChatParticipants: (chatId, participants) => {
      const { chats } = get();
      const next = chats.map(c =>
         Number(c.id) === Number(chatId)
            ? {
                 ...c,
                 participants: Array.isArray(participants) ? participants : undefined,
              }
            : c,
      );
      set({ chats: next });
   },

   // Update ownership locally after server-side transfer
   updateOwnership: (chatId, newOwnerId) => {
      const nid = Number(newOwnerId);
      set(state => {
         const nextChats = state.chats.map(c => {
            if (Number(c.id) !== Number(chatId)) return c;
            const prevOwnerId = Number(
               c.owner_id ??
                  c.ownerId ??
                  c.created_by ??
                  c.creator_id ??
                  (Array.isArray(c.participants)
                     ? c.participants.find(
                          p =>
                             p.role === 'OWNER' ||
                             (typeof p.role === 'string' && p.role.toLowerCase() === 'owner') ||
                             p.isOwner ||
                             p.is_owner ||
                             p.member_role === 'OWNER',
                       )?.user_id
                     : undefined),
            );
            const updatedParticipants = Array.isArray(c.participants)
               ? c.participants.map(p => {
                    const pid = p.user_id ?? p.id;
                    if (Number(pid) === nid) {
                       return { ...p, role: 'OWNER', member_role: 'OWNER', isOwner: true, is_owner: true };
                    }
                    if (Number(pid) === prevOwnerId) {
                       // demote previous owner to MEMBER
                       return { ...p, role: 'MEMBER', member_role: 'MEMBER', isOwner: false, is_owner: false };
                    }
                    return p;
                 })
               : c.participants;
            return { ...c, owner_id: nid, participants: updatedParticipants };
         });
         return { chats: nextChats };
      });
   },

   // 참가자 제거
   removeParticipant: (chatId, userId) => {
      const uid = Number(userId);
      const { chats } = get();
      const next = chats.map(c => {
         if (Number(c.id) === Number(chatId) && Array.isArray(c.participants)) {
            return {
               ...c,
               participants: c.participants.filter(p => {
                  const pid = Number(p.user_id ?? p.id);
                  return pid !== uid;
               }),
            };
         }
         return c;
      });
      set({ chats: next });
   },

   // 채팅방 이름 수정
   updateChatName: (chatId, name) => {
      const { chats } = get();
      const next = chats.map(c => (c.id === chatId ? { ...c, name } : c));
      set({ chats: next });
   },

   updateMessage: (projectId, messageId, updates) => {
      const pid = String(projectId);
      const { messages } = get();
      const list = messages[pid] || [];
      const index = list.findIndex(m => m.message_id === messageId);
      if (index !== -1) {
         const updatedList = [...list];
         updatedList[index] = { ...updatedList[index], ...updates };
         set({ messages: { ...messages, [pid]: updatedList } });
      }
   },

   // 번역 관련 액션들
   setTranslation: (projectId, messageId, translatedText) => {
      const pid = String(projectId);
      const { translations } = get();
      const projectTranslations = translations[pid] || new Map();
      const newTranslations = new Map(projectTranslations);
      newTranslations.set(String(messageId), translatedText);
      set({
         translations: {
            ...translations,
            [pid]: newTranslations,
         },
      });
   },

   getTranslation: (projectId, messageId) => {
      const pid = String(projectId);
      const { translations } = get();
      const projectTranslations = translations[pid] || new Map();
      return projectTranslations.get(String(messageId));
   },

   hasTranslation: (projectId, messageId) => {
      const pid = String(projectId);
      const { translations } = get();
      const projectTranslations = translations[pid] || new Map();
      return projectTranslations.has(String(messageId));
   },

   // 번역 결과를 메시지에 적용
   applyTranslation: (projectId, messageId) => {
      const pid = String(projectId);
      const translatedText = get().getTranslation(pid, messageId);
      if (translatedText) {
         get().updateMessage(pid, messageId, { translatedText });
      }
   },

   setTranslationPreference: (projectId, enabled) => {
      if (projectId == null) return;
      const pid = String(projectId);
      const { translationPreferences } = get();
      const nextPreferences = {
         ...translationPreferences,
         [pid]: Boolean(enabled),
      };
      set({ translationPreferences: nextPreferences });
      persistTranslationPreferences(nextPreferences);
   },

   getTranslationPreference: projectId => {
      if (projectId == null) return false;
      const pid = String(projectId);
      const { translationPreferences } = get();
      return Boolean(translationPreferences[pid]);
   },

   // 메시지 관련 액션들
   clearMessages: projectId => {
      const pid = String(projectId);
      const { messages } = get();
      const nextMessages = { ...messages };
      delete nextMessages[pid];
      set({ messages: nextMessages });
   },

   ensureMessages: projectId => {
      const pid = String(projectId);
      const { messages } = get();
      if (!messages[pid]) {
         const next = { ...messages, [pid]: [] };
         set({ messages: next });
      }
      // 이미 메시지 배열이 존재하면 초기화하지 않고 그대로 반환
      return get().messages[pid] || [];
   },

   addMessage: (projectId, msg) => {
      const pid = String(projectId);
      const { messages, chats } = get();
      const list = messages[pid] || [];

      // 중복 메시지 체크 (WebSocket 실시간 메시지만 체크)
      // DB에서 로드된 메시지는 그대로 추가
      const isWebSocketMessage =
         msg.message_id &&
         (typeof msg.message_id === 'number' ||
            (typeof msg.message_id === 'string' && !msg.message_id.startsWith('temp_')));

      if (isWebSocketMessage) {
         const existingMessage = list.find(
            m =>
               m.message_id === msg.message_id ||
               (m.sender_id === msg.sender_id && m.content === msg.content && m.created_at === msg.created_at),
         );
         if (existingMessage) {
            return; // 이미 존재하는 WebSocket 메시지만 추가하지 않음
         }
      }

      // 메시지 개수 제한 (최근 100개만 유지)
      const MAX_MESSAGES = 100;
      let updatedList = [...list, msg];
      if (updatedList.length > MAX_MESSAGES) {
         updatedList = updatedList.slice(-MAX_MESSAGES);
      }

      const nextMessages = { ...messages, [pid]: updatedList };

      // 채팅 목록의 lastMessage, lastTs 업데이트
      const getMessageTimestampMs = m => {
         const raw =
            m?.created_at ?? m?.createdAt ?? m?.timestamp ?? m?.ts ?? m?.updated_at ?? m?.updatedAt ?? m?.message_id;
         if (raw == null) return Date.now();
         if (typeof raw === 'number') {
            // seconds vs ms
            return raw > 1e12 ? raw : raw * 1000;
         }
         if (typeof raw === 'string') {
            let s = raw.trim();
            if (!/[zZ]|[+-]\d{2}:?\d{2}$/.test(s)) {
               s = `${s}Z`;
            }
            let t = Date.parse(s);
            if (isNaN(t)) {
               // try common format without 'T'
               s = raw.replace(' ', 'T').trim();
               if (!/[zZ]|[+-]\d{2}:?\d{2}$/.test(s)) {
                  s = `${s}Z`;
               }
               t = Date.parse(s);
            }
            return isNaN(t) ? Date.now() : t;
         }
         return Date.now();
      };

      const baseTs = getMessageTimestampMs(msg);

      const formatLastTime = ts => {
         const d = new Date(ts);
         const now = new Date();
         const ymd = x => `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
         const todayKey = ymd(now);
         const yesterday = new Date(now);
         yesterday.setDate(now.getDate() - 1);
         const yKey = ymd(yesterday);
         const key = ymd(d);
         if (key === todayKey) {
            const hh = String(d.getHours()).padStart(2, '0');
            const mm = String(d.getMinutes()).padStart(2, '0');
            return `${hh}:${mm}`;
         }
         if (key === yKey) return '어제';
         const mm = String(d.getMonth() + 1).padStart(2, '0');
         const dd = String(d.getDate()).padStart(2, '0');
         return `${d.getFullYear()}.${mm}.${dd}`;
      };

      const updatedChats = chats.map(c => {
         if (String(c.id) !== pid) return c;

         const prevTsRaw = c.lastTs;
         const prevTs = typeof prevTsRaw === 'number' ? prevTsRaw : Number(prevTsRaw) || 0;
         const isSystem = String(msg?.message_type || '') === 'SYSTEM';

         if (isSystem) {
            return c;
         }

         if (prevTs && baseTs < prevTs) {
            return c;
         }

         return {
            ...c,
            lastMessage: msg.message_type === 'IMAGE' ? '이미지를 보냈습니다.' : msg.content,
            lastTime: formatLastTime(baseTs),
            lastTs: baseTs,
         };
      });

      // 보관함: 이미지 메시지면 실시간 추가 (API 기반이지만 실시간 업데이트 지원)
      const isMember = chats.some(c => String(c.id) === pid);
      if (msg.message_type === 'IMAGE' && isMember) {
         // 임시 ID가 있는 메시지는 보관함에 추가하지 않음 (Optimistic Add 방지)
         if (typeof msg.message_id === 'string' && msg.message_id.startsWith('temp_')) {
            // 임시 메시지는 보관함에 추가하지 않고 채팅 메시지만 처리
         } else {
            const imageSrc = msg.file_url || msg.content;
            const stableId = msg.message_id ?? null;

            // 이미지 URL 생성 로직 개선
            let imageUrl;

            if (isDataUrl(imageSrc)) {
               // data URL인 경우 그대로 사용
               imageUrl = imageSrc;
            } else if (imageSrc.startsWith('/media/')) {
               // 이미 전체 경로인 경우 베이스 URL만 붙여서 완성
               imageUrl = `${MEDIA_BASE.replace(/\/$/, '')}${imageSrc}`;
            } else {
               // 파일명만 있는 경우 buildImageUrl 사용
               imageUrl = buildImageUrl(msg.sender_id, imageSrc, MEDIA_BASE) || imageSrc;
            }

            const imgItem = {
               id: stableId ? String(stableId) : `msg_${Date.now()}`, // 항상 문자열 ID
               project_id: Number(projectId),
               dataUrl: imageUrl, // URL 생성 실패 시 원본 사용
               file_url: msg.file_url ?? null,
               created_at: msg.created_at,
               sender_id: msg.sender_id,
               bookmarked: false, // 새 메시지는 북마크되지 않음
               tags: [],
            };

            // store의 addStorageImage 메소드 사용
            get().addStorageImage(imgItem);
         }
      }

      set({
         messages: nextMessages,
         chats: updatedChats,
      });
   },

   // 방 나가기: 채팅 목록에서 제거하고, 해당 방의 메시지 및 보관함 이미지를 삭제
   removeChat: projectId => {
      const pid = String(projectId);
      const { chats, messages, storageImages, translationPreferences } = get();

      const nextChats = chats.filter(c => String(c.id) !== pid);
      const nextMessages = { ...messages };
      if (nextMessages[pid]) delete nextMessages[pid];
      const nextStorage = storageImages.filter(img => String(img.project_id) !== pid);

      const nextPreferences = { ...translationPreferences };
      if (nextPreferences[pid] !== undefined) {
         delete nextPreferences[pid];
         persistTranslationPreferences(nextPreferences);
      }

      set({
         chats: nextChats,
         messages: nextMessages,
         storageImages: nextStorage,
         translationPreferences: nextPreferences,
      });
   },

   // 활성 채팅방이 아닌 메시지 정리 (메모리 최적화)
   cleanupInactiveMessages: activeProjectIds => {
      const { messages } = get();
      const activeIds = new Set(activeProjectIds.map(String));
      const nextMessages = {};

      // 활성 채팅방의 메시지만 유지
      Object.keys(messages).forEach(pid => {
         if (activeIds.has(pid)) {
            nextMessages[pid] = messages[pid];
         }
      });

      set({ messages: nextMessages });
   },

   // 로컬스토리지에서 채팅방 목록을 다시 불러와 스토어에 반영 (백엔드 연동 시 미사용)
   hydrateChats: () => {
      // 백엔드 연동 시 더 이상 사용하지 않음
   },

   // 백엔드 /query/users/{user_id}/projects 응답으로 프로젝트 채팅 목록을 병합/갱신
   hydrateProjects: responseData => {
      const { chats } = get();
      const projects = responseData?.projects || [];

      // Build a map for quick lookup of existing chats by id (any type)
      const byId = new Map();
      for (const c of chats) {
         byId.set(Number(c.id), c);
      }

      // 시간 포맷팅 함수
      const formatLastTime = ts => {
         const d = new Date(ts);
         const now = new Date();
         const ymd = x => `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
         const todayKey = ymd(now);
         const yesterday = new Date(now);
         yesterday.setDate(now.getDate() - 1);
         const yKey = ymd(yesterday);
         const key = ymd(d);
         if (key === todayKey) {
            const hh = String(d.getHours()).padStart(2, '0');
            const mm = String(d.getMinutes()).padStart(2, '0');
            return `${hh}:${mm}`;
         }
         if (key === yKey) return '어제';
         const mm = String(d.getMonth() + 1).padStart(2, '0');
         const dd = String(d.getDate()).padStart(2, '0');
         return `${d.getFullYear()}.${mm}.${dd}`;
      };

      const getMessageTimestampMs = m => {
         // 백엔드 응답의 다양한 시간 필드 확인 - last_message_created_at 우선
         const raw =
            m?.last_message_created_at ||
            m?.timestamp ||
            m?.last_message_time ||
            m?.updated_at ||
            m?.created_at ||
            m?.createdAt ||
            m?.ts ||
            m?.updated_at ||
            m?.updatedAt ||
            m?.message_id;
         if (raw == null) return 0;
         if (typeof raw === 'number') {
            return raw > 1e12 ? raw : raw * 1000;
         }
         if (typeof raw === 'string') {
            let s = raw.trim();
            if (!/[zZ]|[+-]\d{2}:?\d{2}$/.test(s)) {
               s = `${s}Z`;
            }
            let t = Date.parse(s);
            if (isNaN(t)) {
               s = raw.replace(' ', 'T').trim();
               if (!/[zZ]|[+-]\d{2}:?\d{2}$/.test(s)) {
                  s = `${s}Z`;
               }
               t = Date.parse(s);
            }
            return isNaN(t) ? 0 : t;
         }
         return 0;
      };

      const updated = projects.map(p => {
         const pid = Number(p?.project_id);
         const exist = byId.get(pid);
         const isPrivate = !!p?.is_private; // is_private가 true이면 DM

         // 백엔드 응답의 project_members에서 참여자 정보 추출
         const participants = Array.isArray(p?.project_members)
            ? p.project_members.map(m => {
                 // 디버깅: 프로젝트 멤버 구조 확인
                 console.log(`[chatStore] Project member structure:`, {
                    member: m,
                    user: m?.user,
                    user_id: m?.user?.user_id,
                    nickname: m?.user?.nickname,
                    name: m?.user?.name,
                 });

                 return {
                    user_id: m.user?.user_id,
                    role: m.role,
                    nickname: m.user?.nickname || m.user?.name || '',
                    name: m.user?.name || m.user?.nickname || '',
                    profile_image: m.user?.profile_image || '',
                 };
              })
            : exist?.participants || [];

         // 디버깅: 참여자 목록 확인
         if (participants.length === 0) {
            console.warn(`[chatStore] No participants for project ${pid}:`, {
               project_members: p?.project_members,
               exist_participants: exist?.participants,
            });
         }

         // profile_images가 있으면 참여자 정보에 이미지 추가
         const participantsWithImages =
            Array.isArray(p?.profile_images) && p.profile_images.length > 0
               ? p.profile_images.map((imageUrl, index) => ({
                    user_id: index, // 임시 ID, 실제로는 participants와 매핑 필요
                    nickname: `참여자 ${index + 1}`,
                    name: `참여자 ${index + 1}`,
                    profile_image: imageUrl,
                 }))
               : participants;

         // 백엔드에서 받은 시간 정보 우선 사용
         const backendLastTs = getMessageTimestampMs(p);
         const backendLastTime = backendLastTs > 0 ? formatLastTime(backendLastTs) : '';

         // 1:1 채팅방(DM)의 경우 기존 이름 유지, 그룹 채팅방은 백엔드 이름 사용
         const chatName =
            isPrivate && exist?.name
               ? exist.name // DM이고 기존 이름이 있으면 유지
               : p?.name || p?.project_name || `프로젝트 #${pid}`; // 그 외에는 백엔드 이름 사용

         return {
            id: pid,
            type: isPrivate ? 'dm' : 'project', // is_private 기반으로 type 결정
            name: chatName,
            lastMessage: p?.has_image ? '이미지를 보냈습니다.' : (p?.last_message ?? exist?.lastMessage ?? ''),
            lastTime: backendLastTime || exist?.lastTime || '',
            lastTs: backendLastTs > 0 ? backendLastTs : exist?.lastTs || 0,
            unread: Number(p?.unread_count) || 0,
            participants: participantsWithImages,
            profile_images: p?.profile_images || [], // profile_images 필드 추가
            description: p?.description || p?.project_description || '',
            is_private: isPrivate, // is_private 값 유지
            max_members: p?.max_members || 0,
            owner_id: p?.owner_id ?? null,
            created_at: p?.created_at || p?.joined_at || '',
         };
      });

      // Keep chats that are not represented in the new response (e.g., local temp rooms)
      const incomingIds = new Set(updated.map(c => Number(c.id)));
      const leftovers = chats.filter(c => !incomingIds.has(Number(c.id)));
      const next = [...leftovers, ...updated];
      set({ chats: next });
   },

   // 기존 채팅방들의 lastTime/lastTs를 각 방의 마지막 메시지 기준으로 재계산 (백엔드 연동 시 미사용)
   recomputeChatsMeta: () => {
      // 백엔드 연동 시 더 이상 사용하지 않음
   },

   // 보관함 데이터 설정 (API 기반)
   setStorageData: (items, bookmarkedIds = new Set()) => {
      set({
         storageImages: items || [],
         bookmarkedIds: bookmarkedIds,
         storageLoading: false,
         storageError: null,
      });
   },

   // 보관함 로딩 상태 설정
   setStorageLoading: loading => {
      set({ storageLoading: loading });
   },

   // 보관함 에러 상태 설정
   setStorageError: error => {
      set({ storageError: error, storageLoading: false });
   },

   // 보관함에 새 이미지 추가 (실시간 메시지 수신용)
   addStorageImage: imageItem => {
      const { storageImages } = get();

      // 더 강력한 중복 체크
      const exists = storageImages.some(it => {
         // message_id가 있는 경우 (정상적인 메시지)
         if (imageItem.id && it.id && String(imageItem.id) === String(it.id)) {
            return true;
         }

         // 임시 ID인 경우 URL과 프로젝트로 확인
         if (
            typeof imageItem.id === 'string' &&
            imageItem.id.startsWith('msg_') &&
            typeof it.id === 'string' &&
            it.id.startsWith('msg_')
         ) {
            return (
               it.project_id === imageItem.project_id &&
               it.dataUrl === imageItem.dataUrl &&
               it.created_at === imageItem.created_at
            );
         }

         // file_url이 있는 경우
         if (imageItem.file_url && it.file_url === imageItem.file_url) {
            return it.project_id === imageItem.project_id;
         }

         // dataUrl이 있는 경우
         if (it.dataUrl === imageItem.dataUrl) {
            return it.project_id === imageItem.project_id;
         }

         return false;
      });

      if (!exists) {
         set({ storageImages: [...storageImages, imageItem] });
      }
   },

   // 북마크 상태 토글
   toggleBookmark: mediaId => {
      const { bookmarkedIds, storageImages } = get();
      const newBookmarkedIds = new Set(bookmarkedIds);

      if (newBookmarkedIds.has(mediaId)) {
         newBookmarkedIds.delete(mediaId);
      } else {
         newBookmarkedIds.add(mediaId);
      }

      // storageImages의 bookmarked 상태 업데이트
      const updatedImages = storageImages.map(img =>
         img.id === mediaId ? { ...img, bookmarked: newBookmarkedIds.has(mediaId) } : img,
      );

      set({
         bookmarkedIds: newBookmarkedIds,
         storageImages: updatedImages,
      });
   },
}));
