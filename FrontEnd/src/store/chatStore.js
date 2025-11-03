import { create } from "zustand";

const loadMessages = () => {
  try {
    const raw = localStorage.getItem("chat_messages");
    return raw ? JSON.parse(raw) : {};
  } catch (e) {
    console.warn("Failed to load chat messages from localStorage", e);
    return {};
  }
};

const persistMessages = (messages) => {
  try {
    localStorage.setItem("chat_messages", JSON.stringify(messages));
    return;
  } catch (e) {
    console.warn("Failed to persist chat messages to localStorage (first attempt)", e);
  }
  // Fallback: strip heavy image contents and retry
  try {
    const light = {};
    for (const key of Object.keys(messages || {})) {
      const arr = Array.isArray(messages[key]) ? messages[key] : [];
      light[key] = arr.map((m) => {
        if (m?.message_type === "IMAGE") {
          const { content, file_url, ...rest } = m || {};
          return { ...rest, has_image: true };
        }
        return m;
      });
    }
    localStorage.setItem("chat_messages", JSON.stringify(light));
  } catch (e2) {
    console.warn("Failed to persist chat messages to localStorage (light retry)", e2);
  }
};

const loadStorageImages = () => {
  try {
    const raw = localStorage.getItem("storage_images");
    return raw ? JSON.parse(raw) : [];
  } catch (e) {
    console.warn("Failed to load storage images from localStorage", e);
    return [];
  }
};

const persistStorageImages = (images) => {
  try {
    localStorage.setItem("storage_images", JSON.stringify(images));
    return;
  } catch (e) {
    console.warn("Failed to persist storage images to localStorage (first attempt)", e);
  }
  // Fallback: cap the number of images and retry
  try {
    let capList = Array.isArray(images) ? images.slice(-100) : [];
    while (capList.length > 0) {
      try {
        localStorage.setItem("storage_images", JSON.stringify(capList));
        return;
      } catch {
        capList = capList.slice(Math.ceil(capList.length / 2)); // shrink by half and retry
      }
    }
    // If all else fails, store empty list
    localStorage.setItem("storage_images", JSON.stringify([]));
  } catch (e2) {
    console.warn("Failed to persist storage images to localStorage (capped retry)", e2);
  }
};

// 채팅방 목록 로드/저장 (새로고침 유지)
const loadChats = () => {
  try {
    const raw = localStorage.getItem("chat_items");
    if (raw) return JSON.parse(raw);
  } catch (e) {
    console.warn("Failed to load chats from localStorage", e);
  }
  return [];
};

const persistChats = (chats) => {
  try {
    localStorage.setItem("chat_items", JSON.stringify(chats));
  } catch (e) {
    console.warn("Failed to persist chats to localStorage", e);
  }
};

// 일정(plan) 저장/로드
const loadPlans = () => {
  try {
    const raw = localStorage.getItem("plans");
    if (raw) {
      const parsed = JSON.parse(raw);
      const hasMockSet = typeof mockTitles?.has === 'function';
      const filtered = Array.isArray(parsed)
        ? (hasMockSet ? parsed.filter((p) => !mockTitles.has(p?.title || p?.name)) : parsed)
        : [];
      // migrate: memo -> description
      const migrated = filtered.map((p) =>
        p && typeof p === 'object'
          ? {
              ...p,
              description: p.description != null ? p.description : (p.memo != null ? p.memo : ''),
              name: p.name != null ? p.name : (p.title != null ? p.title : ''),
            }
          : p,
      );
      if (filtered.length !== parsed.length) {
        try {
          localStorage.setItem("plans", JSON.stringify(migrated));
        } catch (e) {
          console.warn("Failed to persist migrated plans", e);
        }
      }
      return migrated;
    }
  } catch (e) {
    console.warn("Failed to load plans from localStorage", e);
  }
  // 기본값: 빈 배열
  return [];
};

const persistPlans = (plans) => {
  try {
    localStorage.setItem("plans", JSON.stringify(plans));
  } catch (e) {
    console.warn("Failed to persist plans to localStorage", e);
  }
};

export const useChatStore = create((set, get) => ({
  // 채팅 목록: localStorage에서 로드 (없으면 기본 더미 데이터)
  chats: loadChats(),
  // 프로젝트별 메시지 저장소: { [projectId]: Message[] }
  messages: loadMessages(),
  // 보관함 이미지 저장소
  storageImages: loadStorageImages(),
  // 일정 저장소: 전역/방별 혼합 리스트 [{ id, title, start, end, time?, project_id|null }]
  plans: loadPlans(),

  // 프로젝트(채널) 추가. 이미 동일 이름이 있으면 기존 것을 반환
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
    persistChats(next);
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
    persistChats(next);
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
        ? { ...c, participants: Array.isArray(participants) ? participants : undefined }
        : c,
    );
    set({ chats: next });
    persistChats(next);
  },

  // 메시지 관련 액션들
  ensureMessages: (projectId) => {
    const pid = String(projectId);
    const { messages } = get();
    if (!messages[pid]) {
      const next = { ...messages, [pid]: [] };
      set({ messages: next });
      persistMessages(next);
    }
  },

  addMessage: (projectId, msg) => {
    const pid = String(projectId);
    const { messages, chats, storageImages } = get();
    const list = messages[pid] || [];
    const nextMessages = { ...messages, [pid]: [...list, msg] };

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
      const fallbackId = msg.message_id ?? Date.now();
      const imgItem = {
        id: fallbackId,
        project_id: Number(projectId),
        dataUrl: imageSrc,
        file_url: msg.file_url ?? null,
        created_at: msg.created_at,
        sender_id: msg.sender_id,
      };
      nextStorage = [...storageImages, imgItem];
    }

    set({
      messages: nextMessages,
      chats: updatedChats,
      storageImages: nextStorage,
    });
    persistMessages(nextMessages);
    persistChats(updatedChats);
    if (nextStorage !== storageImages) persistStorageImages(nextStorage);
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
    // persist all
    persistChats(nextChats);
    persistMessages(nextMessages);
    persistStorageImages(nextStorage);
  },

  // 일정 관련 액션
  addPlan: (plan) => {
    // plan: { title, start, end, time?, project_id|null }
    const { plans } = get();
    const newItem = { id: Date.now(), ...plan };
    const next = [...plans, newItem];
    set({ plans: next });
    persistPlans(next);
    return newItem;
  },

  // 일정 수정 액션
  updatePlan: (id, patch) => {
    const { plans } = get();
    const next = plans.map((p) =>
      p.id === id ? { ...p, ...patch, id: p.id } : p,
    );
    set({ plans: next });
    persistPlans(next);
  },

  removePlan: (id) => {
    const { plans } = get();
    const next = plans.filter((p) => p.id !== id);
    set({ plans: next });
    persistPlans(next);
  },

  getPlansByProject: (projectId) => {
    const { plans } = get();
    if (!projectId) return plans;
    const pid = Number(projectId);
    return plans.filter(
      (p) => p.project_id === null || Number(p.project_id) === pid,
    );
  },

  // 로컬스토리지에서 채팅방 목록을 다시 불러와 스토어에 반영 (페이지 입장 시 동기화 용도)
  hydrateChats: () => {
    const next = loadChats();
    // 보관함 이미지는 여기서 정리하지 않음 (DM 이미지가 초기 로드 시 사라지는 문제 방지)
    set({ chats: next });
  },

  
  // 백엔드 /chat/projects 응답으로 프로젝트 채팅 목록을 병합/갱신
  hydrateProjects: (projects) => {
    const { chats } = get();
    const incoming = Array.isArray(projects) ? projects : [];
    // Build a map for quick lookup of existing project chats by id
    const byId = new Map();
    for (const c of chats) {
      if (c?.type === 'project') byId.set(Number(c.id), c);
    }
    const updatedProjects = incoming.map((p) => {
      const pid = Number(p.project_id);
      const exist = byId.get(pid);
      const lastMsg = p?.last_message;
      const lastMessage = lastMsg?.message_type === 'IMAGE' ? '이미지를 보냈습니다.' : (lastMsg?.content || '');
      return {
        id: pid,
        type: 'project',
        name: p?.project_name || `프로젝트 #${pid}`,
        lastMessage,
        lastTime: exist?.lastTime || '',
        lastTs: exist?.lastTs || 0,
        unread: Number(p?.unread_count) || 0,
        participants: exist?.participants,
      };
    });
    const others = chats.filter((c) => c?.type !== 'project');
    const next = [...others, ...updatedProjects];
    set({ chats: next });
    persistChats(next);
  },

  // 기존 채팅방들의 lastTime/lastTs를 각 방의 마지막 메시지 기준으로 재계산
  recomputeChatsMeta: () => {
    const { chats, messages } = get();
    const getMessageTimestampMs = (m) => {
      const raw =
        m?.created_at ??
        m?.createdAt ??
        m?.timestamp ??
        m?.ts ??
        m?.updated_at ??
        m?.updatedAt ??
        m?.message_id;
      if (raw == null) return null;
      if (typeof raw === "number") return raw > 1e12 ? raw : raw * 1000;
      if (typeof raw === "string") {
        let t = Date.parse(raw);
        if (isNaN(t)) t = Date.parse(raw.replace(" ", "T"));
        return isNaN(t) ? null : t;
      }
      return null;
    };
    const formatLastTime = (ts) => {
      if (!ts) return "";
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

    const updated = chats.map((c) => {
      const pid = String(c.id);
      const list = messages[pid] || [];
      if (!list.length)
        return {
          ...c,
          lastTs: 0,
          lastTime: "",
          lastMessage: "",
        };
      const last = list[list.length - 1];
      const ts = getMessageTimestampMs(last);
      if (!ts) return c;
      return {
        ...c,
        lastTs: ts,
        lastTime: formatLastTime(ts),
        lastMessage:
          last.message_type === "IMAGE" ? "이미지를 보냈습니다." : last.content,
      };
    });
    set({ chats: updated });
    persistChats(updated);
  },
}));
