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
  } catch (e) {
    console.warn("Failed to persist chat messages to localStorage", e);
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
  } catch (e) {
    console.warn("Failed to persist storage images to localStorage", e);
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
  return [
    {
      id: 1,
      type: "project",
      name: "프로젝트 A",
      lastMessage: "이미지를 보냈습니다.",
      lastTime: "오늘 11:08",
      lastTs: Date.now() - 1000 * 60 * 30,
      unread: 2,
    },
    {
      id: 2,
      type: "dm",
      name: "싸피1",
      lastMessage: "피드백 부탁드립니다.",
      lastTime: "어제",
      lastTs: Date.now() - 1000 * 60 * 60 * 24,
      unread: 0,
    },
    {
      id: 3,
      type: "project",
      name: "채널-디자인",
      lastMessage: "내일 회의 일정 공유드려요.",
      lastTime: "어제",
      lastTs: Date.now() - 1000 * 60 * 60 * 12,
      unread: 7,
    },
  ];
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
      // One-time migration: remove previously seeded mock items by title
      const mockTitles = new Set([
        "싸피1 프로젝트 피드백 수정 제출",
        "최종 수정",
        "디자인 목업",
        "기획 회의",
        "기획 회의2",
      ]);
      const filtered = Array.isArray(parsed)
        ? parsed.filter((p) => !mockTitles.has(p?.title))
        : [];
      if (filtered.length !== parsed.length) {
        try {
          localStorage.setItem("plans", JSON.stringify(filtered));
        } catch (e) {
          console.warn("Failed to persist migrated plans", e);
        }
      }
      return filtered;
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
      lastTime: "방금",
      lastTs: Date.now(),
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
  addDMChat: ({ name, id }) => {
    if (!name) return null;
    const { chats } = get();
    const exist = chats.find((c) => c.type === "dm" && c.name === name);
    if (exist) return exist;
    const newItem = {
      id: id || Date.now(),
      type: "dm",
      name,
      lastMessage: "",
      lastTime: "방금",
      lastTs: Date.now(),
      unread: 0,
    };
    const next = [...chats, newItem];
    set({ chats: next });
    persistChats(next);
    return newItem;
  },

  ensureDMChat: (name, id) => {
    const { chats } = get();
    const exist = chats.find((c) => c.type === "dm" && c.name === name);
    if (exist) return exist;
    return get().addDMChat({ name, id });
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

    // 보관함: 이미지 메시지면 저장
    let nextStorage = storageImages;
    if (msg.message_type === "IMAGE") {
      const imgItem = {
        id: msg.message_id,
        project_id: Number(projectId),
        dataUrl: msg.content,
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
    set({ chats: next });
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
      if (!list.length) return c;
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
