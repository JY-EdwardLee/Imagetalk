import { create } from "zustand";

export const useChatStore = create((set, get) => ({
  // 채팅 목록: 백엔드 데이터만 사용
  chats: [],
  // 프로젝트별 메시지 저장소: { [projectId]: Message[] }
  messages: {},
  // 보관함 이미지 저장소
  storageImages: [],
  // 채팅방 리스트 표시 여부
  chatListOpen: true,
  toggleChatList: () => set((state) => ({ chatListOpen: !state.chatListOpen })),
  setChatListOpen: (open) => set({ chatListOpen: open }),
  // 채팅방 리스트 스크롤 위치 (좌측 리스트 유지용)
  chatListScrollTop: 0,
  setChatListScrollTop: (y) => set({ chatListScrollTop: Number(y) || 0 }),

  // 프로젝트(채널) 추가. 백엔드 연동 시 제거 예정
  addProjectChat: ({ name, id }) => {
    if (!name) return null;
    const { chats } = get();
    const exist = chats.find((c) => c.type === "project" && c.name === name);
    if (exist) return exist;

    const newItem = {
      id: id || Date.now(),
      type: "project",
      name,
      lastMessage: "",
      lastTime: "",
      lastTs: 0,
      unread: 0,
    };
    const next = [...chats, newItem];
    set({ chats: next });
    return newItem;
  },

  ensureProjectChat: (name, id) => {
    const { chats } = get();
    const exist = chats.find((c) => c.type === "project" && c.name === name);
    if (exist) return exist;
    return get().addProjectChat({ name, id });
  },

  // 추후 DM 타입도 사용할 경우를 대비해 준비
  addDMChat: ({ name, id, participants }) => {
    if (!name) return null;
    const { chats } = get();
    const exist = chats.find((c) => c.type === "dm" && c.name === name);
    if (exist) return exist;
    const newItem = {
      id: id || Date.now(),
      type: "dm",
      name,
      lastMessage: "",
      lastTime: "",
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
    const exist = chats.find((c) => c.type === "dm" && c.name === name);
    if (exist) return exist;
    return get().addDMChat({ name, id, participants });
  },

  // Set or update participants for a given chat item
  setChatParticipants: (chatId, participants) => {
    const { chats } = get();
    const next = chats.map((c) =>
      c.id === chatId
        ? {
            ...c,
            participants: Array.isArray(participants)
              ? participants
              : undefined,
          }
        : c,
    );
    set({ chats: next });
  },

  // Remove a participant from a chat
  removeParticipant: (chatId, userId) => {
    const { chats } = get();
    const next = chats.map((c) => {
      if (c.id === chatId && Array.isArray(c.participants)) {
        return {
          ...c,
          participants: c.participants.filter((p) => p.user_id !== userId),
        };
      }
      return c;
    });
    set({ chats: next });
  },

  // Update chat name
  updateChatName: (chatId, name) => {
    const { chats } = get();
    const next = chats.map((c) => (c.id === chatId ? { ...c, name } : c));
    set({ chats: next });
  },

  // 메시지 관련 액션들
  clearMessages: (projectId) => {
    const pid = String(projectId);
    const { messages } = get();
    const nextMessages = { ...messages };
    delete nextMessages[pid];
    set({ messages: nextMessages });
  },

  ensureMessages: (projectId) => {
    const pid = String(projectId);
    const { messages } = get();
    if (!messages[pid]) {
      const next = { ...messages, [pid]: [] };
      set({ messages: next });
    }
    // 이미 메시지 배열이 존재하면 초기화하지 않고 그대로 반환
    return messages[pid] || [];
  },

  addMessage: (projectId, msg) => {
    const pid = String(projectId);
    const { messages, chats, storageImages } = get();
    const list = messages[pid] || [];

    // 중복 메시지 체크 (message_id로 확인) - 더 강력한 체크
    const existingMessage = list.find(
      (m) =>
        m.message_id === msg.message_id ||
        (m.sender_id === msg.sender_id &&
          m.content === msg.content &&
          m.created_at === msg.created_at),
    );
    if (existingMessage) {
      return; // 이미 존재하는 메시지는 추가하지 않음
    }

    // 메시지 개수 제한 (최근 100개만 유지)
    const MAX_MESSAGES = 100;
    let updatedList = [...list, msg];
    if (updatedList.length > MAX_MESSAGES) {
      updatedList = updatedList.slice(-MAX_MESSAGES);
    }

    const nextMessages = { ...messages, [pid]: updatedList };

    // 채팅 목록의 lastMessage, lastTs 업데이트
    const getMessageTimestampMs = (m) => {
      const raw =
        m?.created_at ??
        m?.createdAt ??
        m?.timestamp ??
        m?.ts ??
        m?.updated_at ??
        m?.updatedAt ??
        m?.message_id;
      if (raw == null) return Date.now();
      if (typeof raw === "number") {
        // seconds vs ms
        return raw > 1e12 ? raw : raw * 1000;
      }
      if (typeof raw === "string") {
        let t = Date.parse(raw);
        if (isNaN(t)) {
          // try common format without 'T'
          t = Date.parse(raw.replace(" ", "T"));
        }
        return isNaN(t) ? Date.now() : t;
      }
      return Date.now();
    };
    const baseTs = getMessageTimestampMs(msg);
    const formatLastTime = (ts) => {
      const d = new Date(ts);
      const now = new Date();
      const ymd = (x) =>
        `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
      const todayKey = ymd(now);
      const yesterday = new Date(now);
      yesterday.setDate(now.getDate() - 1);
      const yKey = ymd(yesterday);
      const key = ymd(d);
      if (key === todayKey) {
        const hh = String(d.getHours()).padStart(2, "0");
        const mm = String(d.getMinutes()).padStart(2, "0");
        return `${hh}:${mm}`;
      }
      if (key === yKey) return "어제";
      const mm = String(d.getMonth() + 1).padStart(2, "0");
      const dd = String(d.getDate()).padStart(2, "0");
      return `${d.getFullYear()}.${mm}.${dd}`;
    };
    const updatedChats = chats.map((c) =>
      String(c.id) === pid
        ? {
            ...c,
            lastMessage:
              msg.message_type === "IMAGE"
                ? "이미지를 보냈습니다."
                : msg.content,

// Remove a participant from a chat
removeParticipant: (chatId, userId) => {
  const { chats } = get();
  const next = chats.map((c) => {
    if (c.id === chatId && Array.isArray(c.participants)) {
      return {
        ...c,
        participants: c.participants.filter((p) => p.user_id !== userId),
      };
    }
    return c;
  });
  set({ chats: next });
},

// Update chat name
updateChatName: (chatId, name) => {
  const { chats } = get();
  const next = chats.map((c) => (c.id === chatId ? { ...c, name } : c));
  set({ chats: next });
},

// 메시지 관련 액션들
clearMessages: (projectId) => {
  const pid = String(projectId);
  const { messages } = get();
  const nextMessages = { ...messages };
  delete nextMessages[pid];
  set({ messages: nextMessages });
},

ensureMessages: (projectId) => {
  const pid = String(projectId);
  const { messages } = get();
  if (!messages[pid]) {
    const next = { ...messages, [pid]: [] };
    set({ messages: next });
  }
  // 이미 메시지 배열이 존재하면 초기화하지 않고 그대로 반환
  return messages[pid] || [];
},

addMessage: (projectId, msg) => {
  const pid = String(projectId);
  const { messages, chats, storageImages } = get();
  const list = messages[pid] || [];

  // 중복 메시지 체크 (message_id로 확인) - 더 강력한 체크
  const existingMessage = list.find(
    (m) =>
      m.message_id === msg.message_id ||
      (m.sender_id === msg.sender_id &&
        m.content === msg.content &&
        m.created_at === msg.created_at),
  );
  if (existingMessage) {
    return; // 이미 존재하는 메시지는 추가하지 않음
  }

  // 메시지 개수 제한 (최근 100개만 유지)
  const MAX_MESSAGES = 100;
  let updatedList = [...list, msg];
  if (updatedList.length > MAX_MESSAGES) {
    updatedList = updatedList.slice(-MAX_MESSAGES);
  }

  const nextMessages = { ...messages, [pid]: updatedList };

  // 채팅 목록의 lastMessage, lastTs 업데이트
  const getMessageTimestampMs = (m) => {
    const raw =
      m?.created_at ??
      m?.createdAt ??
      m?.timestamp ??
      m?.ts ??
      m?.updated_at ??
      m?.updatedAt ??
      m?.message_id;
    if (raw == null) return Date.now();
    if (typeof raw === "number") {
      // seconds vs ms
      return raw > 1e12 ? raw : raw * 1000;
    }
    if (typeof raw === "string") {
      let t = Date.parse(raw);
      if (isNaN(t)) {
        // try common format without 'T'
        t = Date.parse(raw.replace(" ", "T"));
      }
      return isNaN(t) ? Date.now() : t;
    }
    return Date.now();
  };
  const baseTs = getMessageTimestampMs(msg);
  const formatLastTime = (ts) => {
    const d = new Date(ts);
    const now = new Date();
    const ymd = (x) =>
      `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
    const todayKey = ymd(now);
    const yesterday = new Date(now);
    yesterday.setDate(now.getDate() - 1);
    const yKey = ymd(yesterday);
    const key = ymd(d);
    if (key === todayKey) {
      const hh = String(d.getHours()).padStart(2, "0");
      const mm = String(d.getMinutes()).padStart(2, "0");
      return `${hh}:${mm}`;
    }
    if (key === yKey) return "어제";
    const mm = String(d.getMonth() + 1).padStart(2, "0");
    const dd = String(d.getDate()).padStart(2, "0");
    return `${d.getFullYear()}.${mm}.${dd}`;
  };
  const updatedChats = chats.map((c) =>
    String(c.id) === pid
      ? {
          ...c,
          lastMessage:
            msg.message_type === "IMAGE"
              ? "이미지를 보냈습니다."
              : msg.content,
          lastTime: formatLastTime(baseTs),
          lastTs: baseTs,
        }
      : c,
  );

  // 보관함: 이미지 메시지면 저장 (내가 속한 채팅방만)
  let nextStorage = storageImages;
  const isMember = chats.some((c) => String(c.id) === pid);
  if (msg.message_type === "IMAGE" && isMember) {
    const imageSrc = msg.file_url || msg.content;
    const stableId = msg.message_id ?? null;
    // 중복 방지: 동일 프로젝트에서 같은 message_id 또는 같은 file_url/dataUrl 이 이미 있으면 추가하지 않음
    const exists = storageImages.some((it) => {
      const sameProject = String(it.project_id) === String(projectId);
      if (!sameProject) return false;
      if (stableId != null && it.id === stableId) return true;
      if (msg.file_url && it.file_url && it.file_url === msg.file_url) return true;
      if (!msg.file_url && it.dataUrl && it.dataUrl === imageSrc) return true;
      return false;
    });
    if (!exists) {
      const imgItem = {
        id: stableId ?? Date.now(),
        project_id: Number(projectId),
        dataUrl: imageSrc,
        file_url: msg.file_url ?? null,
        created_at: msg.created_at,
        sender_id: msg.sender_id,
      };
      nextStorage = [...storageImages, imgItem];
    }
  }

  set({
    messages: nextMessages,
    chats: updatedChats,
    storageImages: nextStorage,
  });
},
    });
  },

  // 방 나가기: 채팅 목록에서 제거하고, 해당 방의 메시지 및 보관함 이미지를 삭제
  removeChat: (projectId) => {
    const pid = String(projectId);
    const { chats, messages, storageImages } = get();

    const nextChats = chats.filter((c) => String(c.id) !== pid);
    const nextMessages = { ...messages };
    if (nextMessages[pid]) delete nextMessages[pid];
    const nextStorage = storageImages.filter(
      (img) => String(img.project_id) !== pid,
    );

    set({
      chats: nextChats,
      messages: nextMessages,
      storageImages: nextStorage,
    });
  },

  // 활성 채팅방이 아닌 메시지 정리 (메모리 최적화)
  cleanupInactiveMessages: (activeProjectIds) => {
    const { messages } = get();
    const activeIds = new Set(activeProjectIds.map(String));
    const nextMessages = {};

    // 활성 채팅방의 메시지만 유지
    Object.keys(messages).forEach((pid) => {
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
  hydrateProjects: (responseData) => {
    const { chats } = get();
    const projects = responseData?.projects || [];

    // Build a map for quick lookup of existing chats by id (any type)
    const byId = new Map();
    for (const c of chats) {
      byId.set(Number(c.id), c);
    }

    // 시간 포맷팅 함수
    const formatLastTime = (ts) => {
      const d = new Date(ts);
      const now = new Date();
      const ymd = (x) =>
        `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
      const todayKey = ymd(now);
      const yesterday = new Date(now);
      yesterday.setDate(now.getDate() - 1);
      const yKey = ymd(yesterday);
      const key = ymd(d);
      if (key === todayKey) {
        const hh = String(d.getHours()).padStart(2, "0");
        const mm = String(d.getMinutes()).padStart(2, "0");
        return `${hh}:${mm}`;
      }
      if (key === yKey) return "어제";
      const mm = String(d.getMonth() + 1).padStart(2, "0");
      const dd = String(d.getDate()).padStart(2, "0");
      return `${d.getFullYear()}.${mm}.${dd}`;
    };

    const getMessageTimestampMs = (m) => {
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
      if (typeof raw === "number") {
        return raw > 1e12 ? raw : raw * 1000;
      }
      if (typeof raw === "string") {
        let t = Date.parse(raw);
        if (isNaN(t)) {
          t = Date.parse(raw.replace(" ", "T"));
        }
        return isNaN(t) ? 0 : t;
      }
      return 0;
    };

    const updated = projects.map((p) => {
      const pid = Number(p?.project_id);
      const exist = byId.get(pid);
      const isPrivate = !!p?.is_private; // is_private가 true이면 DM

      // 백엔드 응답의 project_members에서 참여자 정보 추출
      const participants = Array.isArray(p?.project_members)
        ? p.project_members.map((m) => {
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
              nickname: m.user?.nickname || m.user?.name || "",
              name: m.user?.name || m.user?.nickname || "",
              profile_image: m.user?.profile_image || "",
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
      const backendLastTime =
        backendLastTs > 0 ? formatLastTime(backendLastTs) : "";

      // 1:1 채팅방(DM)의 경우 기존 이름 유지, 그룹 채팅방은 백엔드 이름 사용
      const chatName =
        isPrivate && exist?.name
          ? exist.name // DM이고 기존 이름이 있으면 유지
          : p?.name || p?.project_name || `프로젝트 #${pid}`; // 그 외에는 백엔드 이름 사용

      return {
        id: pid,
        type: isPrivate ? "dm" : "project", // is_private 기반으로 type 결정
        name: chatName,
        lastMessage: p?.has_image
          ? "이미지"
          : (p?.last_message ?? exist?.lastMessage ?? ""),
        lastTime: backendLastTime || exist?.lastTime || "",
        lastTs: backendLastTs > 0 ? backendLastTs : exist?.lastTs || 0,
        unread: Number(p?.unread_count) || 0,
        participants: participantsWithImages,
        profile_images: p?.profile_images || [], // profile_images 필드 추가
        description: p?.description || p?.project_description || "",
        is_private: isPrivate, // is_private 값 유지
        max_members: p?.max_members || 0,
        owner_id: p?.owner_id ?? null,
        created_at: p?.created_at || p?.joined_at || "",
      };
    });
    // Keep chats that are not represented in the new response (e.g., local temp rooms)
    const incomingIds = new Set(updated.map((c) => Number(c.id)));
    const leftovers = chats.filter((c) => !incomingIds.has(Number(c.id)));
    const next = [...leftovers, ...updated];
    set({ chats: next });
  },

  // 기존 채팅방들의 lastTime/lastTs를 각 방의 마지막 메시지 기준으로 재계산 (백엔드 연동 시 미사용)
  recomputeChatsMeta: () => {
    // 백엔드 연동 시 더 이상 사용하지 않음
  },
}));
