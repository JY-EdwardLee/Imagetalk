import { useEffect, useMemo, useRef, useState, useCallback } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import useDrawingStore from "../../store/drawingStore";
import ChatBubble from "./ChatBubble";
import ChatField from "./ChatField";
import ChatSidePanel from "./ChatSidePanel";
import "./ChatRoom.css";
import { useUserStore } from "../../store/userStore";
import { useAuthStore } from "../../store/auth";
import ProjectImage from "../chatlist/ProjectImage";

// use global socket singleton
import { getSocket } from "../../socket/client";
// auth headers not required in test stage
import {
  isDataUrl,
  buildImageUrl,
  formatDateKey,
  formatDateLabel,
} from "../../utils/chatUtils";
import {
  getMessages as apiGetMessages,
  getMembers as apiGetMembers,
  ensureDirectChat as apiEnsureDirectChat,
  listMyProjects as apiListMyProjects,
  createCanvas as apiCreateCanvas,
  createScheduleAI,
} from "../../apis/chatApi";

const SOCKET_URL = "https://dev.ssafy-playcon.co.kr/";
const MEDIA_BASE = import.meta.env.VITE_MEDIA_BASE_URL || SOCKET_URL;

const EMPTY_MESSAGES = [];

const ChatRoom = () => {
  const { projectId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const isDirectId =
    typeof projectId === "string" && projectId.startsWith("direct_");
  const pid = isDirectId ? null : Number(projectId);
  const storageImages = useChatStore((s) => s.storageImages);

  // State for real-time participants from API
  const [apiParticipants, setApiParticipants] = useState([]);

  // Fetch participants from API for project chats
  useEffect(() => {
    if (pid && !isDirectId) {
      const fetchParticipants = async () => {
        try {
          const data = await apiGetMembers(pid);
          const members = Array.isArray(data?.project_members)
            ? data.project_members
            : [];
          const mapped = members.map((m) => {
            const user = m?.user || {};
            const uid = Number(user?.user_id);
            
            // 디버깅: 멤버 구조 확인
            console.log(`[ChatRoom] Member structure:`, {
              member: m,
              user: user,
              user_id: user?.user_id,
              nickname: user?.nickname,
              name: user?.name,
            });
            
            return {
              id: uid,
              name: user?.nickname || user?.name || "",
              isOwner: String(m?.role || "") === "OWNER",
              avatarUrl: user?.profile_image || "",
              profile_image: user?.profile_image || "",
            };
          });
          setApiParticipants(mapped);
        } catch (e) {
          console.warn("[fetch participants error]", e);
          setApiParticipants([]);
        }
      };
      fetchParticipants();
    } else {
      setApiParticipants([]);
    }
  }, [pid, isDirectId]);
  // DM helpers (early): decide if DM and compute dmRoom first to avoid TDZ
  const isDM =
    (typeof projectId === "string" && projectId.startsWith("direct_")) || false;
  // For backend compliance: map DM to numeric project project_id
  const [dmProjectId, setDmProjectId] = useState(null);
  const dmRoom = useMemo(() => {
    if (!isDM) return null;
    const idFromRoute =
      typeof projectId === "string" && projectId.startsWith("direct_")
        ? String(projectId)
        : null;
    return idFromRoute;
  }, [isDM, projectId]);

  const chat = useChatStore((s) => {
    const targetId = isDirectId
      ? String(dmRoom || String(projectId))
      : String(pid);
    return s.chats.find((c) => String(c.id) === targetId);
  });
  const headerTitle =
    location.state?.title || chat?.name || (pid ? `프로젝트 #${pid}` : "");
  // Robust DM detection: route-based OR chat metadata
  const isDMRoom = useMemo(() => {
    const byRoute = isDirectId || isDM;
    const byMeta = !!(chat?.is_private || String(chat?.chat_type) === "direct");
    return byRoute || byMeta;
  }, [isDirectId, isDM, chat?.is_private, chat?.chat_type]);
  const [input, setInput] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [selectedImage, setSelectedImage] = useState(null);
  const [messagesLoaded, setMessagesLoaded] = useState(false);
  const socketRef = useRef(null);
  const bodyRef = useRef(null);
  // AI 모달 상태
  const [aiOpen, setAiOpen] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState(null);
  const [aiMessages, setAiMessages] = useState([]);
  const [aiSelected, setAiSelected] = useState(() => new Set());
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

  // Lightweight toast
  const [toast, setToast] = useState(null);
  const toastTimerRef = useRef(null);
  const showToast = (msg, ms = 1500) => {
    try {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    } catch {
      /* ignore */
    }
    setToast(String(msg || ""));
    toastTimerRef.current = setTimeout(() => setToast(null), ms);
  };
  const meId = useUserStore((s) => s.me?.user_id);
  const profiles = useUserStore((s) => s.profiles);
  const friends = useUserStore((s) => s.friends);
  const myUserId = useMemo(() => meId ?? 1, [meId]);

  const resolveById = useCallback(
    (uidRaw) => {
      const uid = uidRaw == null ? null : Number(uidRaw);
      if (uid == null || isNaN(uid)) return null;
      return (
        profiles?.[uid] ||
        friends?.find?.((f) => Number(f.user_id) === uid) ||
        null
      );
    },
    [profiles, friends],
  );

  const resolveByName = useCallback(
    (n) => {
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
    },
    [profiles, friends],
  );

  // Messages snapshot for participants calculation only (uses route-derived key)
  const routeKey = isDirectId ? String(projectId) : String(pid || "");
  const messagesForParticipants = useChatStore((s) => {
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
          for (
            let i = messagesForParticipants.length - 1;
            i >= 0 && ids.length < 2;
            i--
          ) {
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
        name: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || "나",
        nickname: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || "나",
        isOwner: true,
        avatarUrl: myProfile?.profile_image || myProfileCache?.profile_image || "",
        profile_image: myProfile?.profile_image || myProfileCache?.profile_image || "",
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
    // Project: use API participants for real-time data, fallback to chat participants
    const base =
      apiParticipants.length > 0
        ? apiParticipants
        : Array.isArray(chat?.participants)
          ? chat.participants
          : [];
    
    // 디버깅: 참여자 목록 확인
    console.log(`[ChatRoom] Participants for project ${projectId}:`, {
      chat_participants: chat?.participants,
      apiParticipants,
      base,
      chat_id: chat?.id,
    });
    
    const out = base.map((p) => {
      const uid = Number(p.user_id ?? p.id);
      const nm = p.nickname || p.name || "";
      const img = p.profile_image || p.avatarUrl || "";
      return {
        id: uid,
        name: nm,
        nickname: nm,
        isOwner: String(p.role || "") === "OWNER",
        avatarUrl: img,
        profile_image: img,
      };
    });
    const hasMe = out.some((u) => Number(u.id) === Number(myUserId));
    if (!hasMe) {
      // Get my profile from authStore (has full user data)
      const myProfile = useAuthStore.getState().user;
      const myProfileCache = useUserStore.getState().profiles[myUserId];
      out.unshift({
        id: Number(myUserId),
        name: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || "나",
        nickname: myProfile?.nickname || myProfile?.name || myProfileCache?.nickname || "나",
        isOwner: true,
        avatarUrl: myProfile?.profile_image || myProfileCache?.profile_image || "",
        profile_image: myProfile?.profile_image || myProfileCache?.profile_image || "",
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
  ]);

  // DM helpers
  // Note: isDM already computed from route; chat?.type may be unset on first render
  const counterpartId = useMemo(() => {
    const other = (participants || []).find(
      (p) => Number(p.id) !== Number(myUserId),
    );
    return other ? Number(other.id) : null;
  }, [participants, myUserId]);
  // Fallback: parse counterpart from dmRoom pattern if not resolved from participants
  const parsedCounterpartId = useMemo(() => {
    if (counterpartId) return Number(counterpartId);
    const m = /^direct_(\d+)_(\d+)$/.exec(String(dmRoom || ""));
    if (!m) return null;
    const a = Number(m[1]);
    const b = Number(m[2]);
    const meId = Number(myUserId);
    if (meId === a) return b;
    if (meId === b) return a;
    return null;
  }, [counterpartId, dmRoom, myUserId]);

  const roomKey = useMemo(
    () =>
      isDM
        ? dmProjectId != null
          ? String(dmProjectId)
          : dmRoom
            ? String(dmRoom)
            : null
        : String(pid || ""),
    [isDM, dmProjectId, dmRoom, pid],
  );

  // Actual messages for rendering and reconciliation: prefer roomKey, fallback to routeKey
  const messages = useChatStore((s) => {
    const primary = roomKey;
    if (primary && s.messages[primary]) return s.messages[primary];
    const fallback = routeKey;
    return fallback && s.messages[fallback]
      ? s.messages[fallback]
      : EMPTY_MESSAGES;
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
      const resolve = (uid) =>
        profiles?.[uid] ||
        friends?.find?.((f) => Number(f.user_id) === uid) ||
        {};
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
            profile_image: otherP?.profile_image ?? otherP?.avatarUrl ?? "",
          }
        : null;
      const parts = [mePart, otherPart].filter(Boolean);
      const name =
        otherPart?.nickname || otherPart?.name || headerTitle || "DM";
      const ensured = st.ensureDMChat(name, String(dmRoom), parts);
      if (ensured?.id) {
        useChatStore.getState().setChatParticipants?.(ensured.id, parts);
      }
      st.ensureMessages(String(dmRoom));
    } catch (e) {
      console.warn("[ensure dm on mount error]", e);
    }
  }, [
    isDM,
    dmRoom,
    chat,
    parsedCounterpartId,
    myUserId,
    profiles,
    friends,
    headerTitle,
  ]);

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
      if (
        m?.message_type === "IMAGE" &&
        (!m.content || typeof m.content !== "string")
      ) {
        let rec = imgMap.get(Number(m.message_id));
        if (!rec) {
          // Fallback: find by same project and nearest created_at
          const targetTs =
            Date.parse(m?.created_at || m?.updated_at || "") || 0;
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
          msg = {
            ...m,
            content: rec.dataUrl,
            file_url: rec.file_url || rec.dataUrl,
          };
        }
      }
      items.push({ type: "msg", key: m.message_id, msg });
    }
    return items;
  }, [messages, storageImages, pid]);

  // Scroll to bottom on mount and whenever messages are loaded
  useEffect(() => {
    if (!messagesLoaded) return;
    try {
      const el = bodyRef.current;
      if (!el) return;
      el.scrollTop = el.scrollHeight;
    } catch {
      // ignore scroll errors
    }
  }, [messagesLoaded, renderItems.length]);

  // (removed periodic REST polling; rely on socket events and initial load)

  // Ensure DM has a backing numeric project_id (create or reuse existing)
  useEffect(() => {
    if (!isDM) return;
    if (!parsedCounterpartId) return;
    (async () => {
      try {
        const data = await apiEnsureDirectChat(
          Number(myUserId),
          Number(parsedCounterpartId),
        );
        const proj = Number(data?.project_id);
        if (Number.isFinite(proj)) {
          setDmProjectId(proj);
          return;
        }
      } catch (e) {
        console.warn("[dm project ensure failed]", e);
        // Fallback: discover existing DM project by listing and checking members
        const listData = await apiListMyProjects(Number(myUserId));
        const projects = Array.isArray(listData?.projects)
          ? listData.projects
          : [];
        for (const p of projects) {
          if (String(p?.chat_type) !== "direct") continue;
          const mData = await apiGetMembers(Number(p.project_id));
          const members = Array.isArray(mData?.project_members)
            ? mData.project_members
            : [];
          const hasFriend = members.some(
            (m) => Number(m?.user?.user_id) === Number(parsedCounterpartId),
          );
          const hasMe = members.some(
            (m) => Number(m?.user?.user_id) === Number(myUserId),
          );
          if (hasFriend && hasMe) {
            setDmProjectId(Number(p.project_id));
            break;
          }
        }
        showToast("DM 방을 찾지 못했습니다.");
      }
    })();
  }, [isDM, parsedCounterpartId, myUserId]);

  // socket.io lifecycle effect (depend only on room identity)
  useEffect(() => {
    // Set messages loaded to true for initial scroll
    setMessagesLoaded(true);

    // Initial REST only for project rooms
    if (!isDM) {
      (async () => {
        // Validate pid
        if (!Number.isFinite(Number(pid))) {
          console.warn("[init guard] invalid project id", pid);
          showToast("잘못된 프로젝트 방입니다. 목록으로 돌아갑니다.");
          setTimeout(
            () => navigate("/", { state: { openSidebar: true } }),
            1200,
          );
          return;
        }
        try {
          const data = await apiGetMessages(pid);
          const list = Array.isArray(data?.messages) ? data.messages : [];
          const normalized = list.map((m) => {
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

            if (m?.message_type === "IMAGE") {
              const rawName = m?.media?.file_name || m?.media?.file_url || "";
              const fileName = isDataUrl(rawName) ? "" : rawName;
              const built = buildImageUrl(m?.sender_id, fileName, MEDIA_BASE);
              const url =
                built ||
                (isDataUrl(m?.file_url) ? m.file_url : null) ||
                (isDataUrl(m?.content) ? m.content : null);
              return { ...normalizedMsg, file_url: url || "" };
            }
            return normalizedMsg;
          });
          const state = useChatStore.getState();

          // 채팅방 메시지 초기화 후 서버 메시지로 교체
          state.clearMessages(pid);
          normalized.forEach((m) => state.addMessage(pid, m));
        } catch (e) {
          console.warn("[init messages http error]", e);
          showToast("채팅 불러오기에 실패했습니다.");
        }
        try {
          const data2 = await apiGetMembers(pid);
          const members = Array.isArray(data2?.project_members)
            ? data2.project_members
            : [];
          const mapped = members.map((m) => {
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
              nickname: user?.nickname || user?.name || "",
              name: user?.name || user?.nickname || "",
              profile_image: user?.profile_image || "",
            };
          });
          useChatStore.getState().setChatParticipants?.(pid, mapped);
        } catch (e) {
          console.warn("[init members error]", e);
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
    console.log("[chatroom] mount", {
      roomKey,
      isDM,
      connected: socket.connected,
    });
    const onConnect = () => console.log("[socket] connected");
    const onConnectError = (err) =>
      console.warn("[socket] connect_error", err?.message || err);
    const onDisconnect = (reason) =>
      console.warn("[socket] disconnect", reason);
    socket.on("connect", onConnect);
    socket.on("connect_error", onConnectError);
    socket.on("disconnect", onDisconnect);

    // image processing status and canvas updates (server S→C events)
    const onImageProcessing = () => {
      try {
        showToast("이미지 업로드 중…");
      } catch (e) {
        void e;
      }
    };
    const onCanvasUpdate = (data) => {
      console.log("[canvas_update]", data);
    };
    socket.on("image_processing", onImageProcessing);
    socket.on("canvas_update", onCanvasUpdate);
    const onImageComplete = (data) => {
      try {
        const key = String(roomKey || pid);
        if (!key) return;
        const url =
          buildImageUrl(data?.user_id, data?.content, MEDIA_BASE) ||
          data?.file_url ||
          data?.content;
        const normalized = {
          message_id: data?.message_id ?? Date.now(),
          project_id: key,
          sender_id: data?.user_id,
          content: url,
          message_type: "IMAGE",
          canvas_id: data?.canvas_id ?? null,
          file_url: url,
          created_at: data?.timestamp,
          updated_at: data?.timestamp,
        };
        const st = useChatStore.getState();
        st.ensureMessages(key);
        st.addMessage(key, normalized);
      } catch (e) {
        console.warn("[image_complete handler error]", e);
      }
    };
    socket.on("image_complete", onImageComplete);

    // Fallback listener: when server omits room_id, append to current room
    const onChatMessage = (data) => {
      try {
        if (!data) return;
        if (data.room_id != null) return; // let global handler process
        const key = String(roomKey || pid);
        if (!key) return;
        const url =
          data.message_type === "IMAGE"
            ? isDataUrl(data.content)
              ? data.content
              : buildImageUrl(data.user_id, data.content, MEDIA_BASE) ||
                data.file_url ||
                data.content
            : data.content;
        const normalized = {
          message_id: data?.message_id ?? Date.now(),
          project_id: key,
          sender_id: data.user_id,
          content: url,
          message_type: data.message_type,
          canvas_id: data.canvas_id ?? null,
          file_url: data.message_type === "IMAGE" ? url : undefined,
          created_at: data.timestamp,
          updated_at: data.timestamp,
        };
        const st = useChatStore.getState();
        st.ensureMessages(key);
        st.addMessage(key, normalized);
      } catch (e) {
        console.warn("[local chat_message handler error]", e);
      }
    };
    socket.on("chat_message", onChatMessage);

    const userInfo = {
      user_id: Number(myUserId),
      name: "나",
    };
    try {
      if (isDM) {
        if (!dmProjectId) {
          console.log("[socket join skipped] DM project not ready");
        } else {
          const payload = { room: String(dmProjectId), user_info: userInfo };
          console.log("[socket emit] join_room (dm)", payload);
          socket.emit("join_room", payload);
        }
      } else {
        const payload = { room: String(roomKey || pid), user_info: userInfo };
        console.log("[socket emit] join_room", payload);
        if (payload.room) socket.emit("join_room", payload);
      }
    } catch (e) {
      console.warn("[join error]", e);
    }

    return () => {
      console.log("[chatroom] unmount");
      socket.off("connect", onConnect);
      socket.off("connect_error", onConnectError);
      socket.off("disconnect", onDisconnect);
      socket.off("image_processing", onImageProcessing);
      socket.off("canvas_update", onCanvasUpdate);
      socket.off("image_complete", onImageComplete);
      socket.off("chat_message", onChatMessage);
      try {
        if (roomKey) {
          socket.emit("leave_room", { room: String(roomKey) });
        }
      } catch (e) {
        console.warn("[leave error]", e);
      }
      socketRef.current = null;
    };
  }, [roomKey, isDM, pid, dmProjectId, myUserId, navigate]);

  const openImage = async (msg) => {
    const imageSrc = msg?.file_url || msg?.content || null;
    if (!imageSrc) return;
    const project = isDM ? Number(dmProjectId) : Number(pid);
    const rawCanvasId =
      msg?.canvas_id ?? msg?.canvasId ?? msg?.canvas?.canvas_id;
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
      console.log("[nav] to canvas by id", canvasId);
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
        const newCanvasId = Number(
          data?.canvas_id ??
            data?.canvas?.canvas_id ??
            data?.canvas_room?.canvas_id,
        );
        if (Number.isFinite(newCanvasId)) {
          console.log("[nav] to new canvas", newCanvasId);
          navigate(`/canvas/${newCanvasId}`);
          return;
        }
      } catch (e) {
        console.warn("[canvas create error]", e);
      }
    }

    // 3) 실패 시: 최소한 캔버스 페이지로 이동해 로컬 캔버스로 사용
    console.log("[nav] fallback to /canvas");
    navigate("/canvas");
  };

  const closeImage = () => setSelectedImage(null);

  const handleSend = () => {
    const content = input.trim();
    if (!content || !socketRef.current) return;
    try {
      if (isDM) {
        if (!dmProjectId) {
          showToast("연결 중…");
          return;
        }
        const room = String(dmProjectId);
        socketRef.current.emit("send_message", {
          room,
          message_data: {
            user_id: Number(myUserId),
            message_type: "TEXT",
            content,
            timestamp: new Date().toISOString(),
          },
        });
      } else {
        socketRef.current.emit("send_message", {
          room: String(roomKey || pid),
          message_data: {
            user_id: Number(myUserId),
            message_type: "TEXT",
            content,
            timestamp: new Date().toISOString(),
          },
        });
      }
    } catch (e) {
      console.warn("[send error]", e);
    }
    // Optimistic add for TEXT
    try {
      const now = new Date().toISOString();
      useChatStore.getState().addMessage(roomKey || pid, {
        message_id: Date.now(),
        project_id: roomKey || pid,
        sender_id: myUserId,
        content,
        message_type: "TEXT",
        canvas_id: null,
        created_at: now,
        updated_at: now,
      });
    } catch (e) {
      console.warn("[optimistic text add error]", e);
    }
    setInput("");
    // Ensure view moves to the latest message
    scrollToBottom();
    setTimeout(scrollToBottom, 0);
  };

  // AI 모달: 열기 및 메시지 재조회
  const openAiModal = async () => {
    try {
      setAiError(null);
      const project = isDM ? Number(dmProjectId) : Number(pid);
      if (!Number.isFinite(project)) {
        showToast("방 정보가 준비되지 않았습니다.");
        return;
      }
      setAiOpen(true);
      setAiLoading(true);
      const data = await apiGetMessages(project);
      const list = Array.isArray(data?.messages) ? data.messages : [];
      setAiMessages(list);
      setAiSelected(new Set());
    } catch (e) {
      console.warn("[ai modal load messages error]", e);
      setAiError("메시지 불러오기에 실패했습니다.");
    } finally {
      setAiLoading(false);
    }
  };

  // AI 모달: 메시지 선택 토글
  const toggleSelectMsg = (mid) => {
    setAiSelected((prev) => {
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
        showToast("방 정보가 준비되지 않았습니다.");
        return;
      }
      const selectedInOrder = aiMessages.filter((m) => aiSelected.has(m.message_id));
      if (selectedInOrder.length === 0) {
        showToast("메시지를 선택해주세요.");
        return;
      }
      const payload = {
        project_id: Number(project),
        user_id: Number(myUserId),
        dialogue: selectedInOrder.map((m) => ({
          sender_id: Number(m.sender_id),
          content: String(m.content ?? ""),
          created_at: String(m.created_at ?? m.updated_at ?? new Date().toISOString()),
        })),
      };
      setAiLoading(true);
      await createScheduleAI(payload);
      showToast("AI 일정 생성 요청을 보냈습니다.");
      setAiOpen(false);
    } catch (e) {
      console.warn("[schedule_ai error]", e);
      setAiError("요청에 실패했습니다. 잠시 후 다시 시도해주세요.");
    } finally {
      setAiLoading(false);
    }
  };

  const handleSendImage = (dataUrl) => {
    if (!dataUrl || !socketRef.current) return;
    // dataUrl format: data:image/{ext};base64,{base64}
    const [header, base64] = String(dataUrl).split(",");
    let ext = "png";
    const m = /^data:image\/(\w+);base64$/.exec(header || "");
    if (m && m[1]) ext = m[1];
    const fileName = `image.${ext}`;

    try {
      // 이미지 전송 전 소켓 연결 상태 확인
      if (!socketRef.current?.connected) {
        showToast("연결이 끊겼습니다. 잠시 후 다시 시도해주세요.");
        return;
      }

      if (isDM) {
        if (!dmProjectId) {
          showToast("연결 중…");
          return;
        }
        const room = String(dmProjectId);
        socketRef.current.emit("send_message", {
          room,
          message_data: {
            user_id: Number(myUserId),
            message_type: "IMAGE",
            content: `${header},${base64}`,
            file_name: fileName,
            file_extension: ext,
            timestamp: new Date().toISOString(),
          },
        });
      } else {
        socketRef.current.emit("send_message", {
          room: String(roomKey || pid),
          message_data: {
            user_id: Number(myUserId),
            message_type: "IMAGE",
            content: `${header},${base64}`,
            file_name: fileName,
            file_extension: ext,
            timestamp: new Date().toISOString(),
          },
        });
      }
    } catch (e) {
      console.warn("[send image error]", e);
    }

    // Optimistic add for IMAGE
    try {
      const now = new Date().toISOString();
      useChatStore.getState().addMessage(roomKey || pid, {
        message_id: Date.now(),
        project_id: roomKey || pid,
        sender_id: myUserId,
        content: dataUrl,
        message_type: "IMAGE",
        canvas_id: null,
        file_url: dataUrl,
        created_at: now,
        updated_at: now,
      });
    } catch (e) {
      console.warn("[optimistic image add error]", e);
    }
    // Scroll after image send as well
    scrollToBottom();
    setTimeout(scrollToBottom, 0);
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
        <Link
          to="/"
          state={{ openSidebar: true }}
          aria-label="back"
          className="chatroom__back"
        >
          ←
        </Link>
        <div className="chatroom__header-info">
          <div className="chatroom__avatar">
            <ProjectImage
              type={chat?.is_private ? "dm" : "project"}
              participants={participants?.map((p) => ({
                id: p.id,
                profile_image: p.profile_image,
              }))}
              name={headerTitle}
              size={36}
            />
          </div>
          <div className="chatroom__title-wrap">
            <div className="chatroom__title-text">{headerTitle}</div>
            <div className="chatroom__subtitle">
              {participants && participants.length > 0
                ? participants.map((p) => p.name).join(", ")
                : ""}
            </div>
          </div>
        </div>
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
          projectId={isDMRoom ? dmProjectId : pid}
          isDirectMessage={isDMRoom}
        />
      </div>

      <div className="chatroom__body" ref={bodyRef}>
        {renderItems.map((it) =>
          it.type === "sep" ? (
            <div key={it.key} className="chatroom__date-sep">
              <span className="chatroom__date-sep-label">{it.label}</span>
            </div>
          ) : (
            (() => {
              const sid = Number(it.msg.sender_id);
              // 백엔드 응답의 user 객체에서 정보 가져오기
              const userFromMsg = it.msg?.user;
              const prof =
                userFromMsg ||
                profiles?.[sid] ||
                friends?.find?.((f) => Number(f.user_id) === sid) ||
                {};
              const displayName =
                prof?.nickname || prof?.name || it.msg.sender_name;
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
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.8)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 1000,
            cursor: "zoom-out",
          }}
        >
          <img
            src={selectedImage}
            alt="preview"
            style={{
              maxWidth: "90vw",
              maxHeight: "90vh",
              borderRadius: 8,
              boxShadow: "0 8px 24px rgba(0,0,0,0.6)",
            }}
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
      {toast && (
        <div
          style={{
            position: "fixed",
            left: 0,
            right: 0,
            bottom: 72,
            margin: "0 auto",
            maxWidth: 480,
            background: "rgba(0,0,0,0.8)",
            color: "#fff",
            padding: "8px 12px",
            borderRadius: 8,
            textAlign: "center",
            zIndex: 2000,
            pointerEvents: "none",
          }}
        >
          {toast}
        </div>
      )}

      {aiOpen && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.35)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 2100,
          }}
          onClick={() => !aiLoading && setAiOpen(false)}
        >
          <div
            style={{
              width: "min(720px, 92vw)",
              maxHeight: "80vh",
              background: "#fff",
              borderRadius: 12,
              boxShadow: "0 12px 40px rgba(0,0,0,0.25)",
              overflow: "hidden",
              display: "flex",
              flexDirection: "column",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ padding: 16, borderBottom: "1px solid #eee" }}>
              <div style={{ fontWeight: 700 }}>AI 일정 생성</div>
              <div style={{ fontSize: 12, color: "#666", marginTop: 4 }}>
                대화에서 일정 관련 메시지를 선택해 전송하세요.
              </div>
            </div>
            <div style={{ padding: 12, overflow: "auto" }}>
              {aiLoading ? (
                <div style={{ padding: 24, textAlign: "center" }}>불러오는 중…</div>
              ) : aiError ? (
                <div style={{ padding: 24, color: "#d00", textAlign: "center" }}>{aiError}</div>
              ) : aiMessages.length === 0 ? (
                <div style={{ padding: 24, textAlign: "center" }}>메시지가 없습니다.</div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {aiMessages.map((m) => {
                    const checked = aiSelected.has(m.message_id);
                    const ts = m.created_at || m.updated_at;
                    return (
                      <label
                        key={m.message_id}
                        style={{
                          display: "flex",
                          gap: 8,
                          alignItems: "flex-start",
                          border: checked ? "1px solid #4f46e5" : "1px solid #eee",
                          borderRadius: 8,
                          padding: 10,
                          background: checked ? "#f5f7ff" : "#fff",
                          cursor: "pointer",
                        }}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleSelectMsg(m.message_id)}
                          style={{ marginTop: 2 }}
                        />
                        <div style={{ flex: 1 }}>
                          <div style={{ fontSize: 12, color: "#666" }}>
                            보낸이 #{m.sender_id} · {ts}
                          </div>
                          <div style={{ whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
                            {String(m.content ?? "")}
                          </div>
                        </div>
                      </label>
                    );
                  })}
                </div>
              )}
            </div>
            <div
              style={{
                padding: 12,
                borderTop: "1px solid #eee",
                display: "flex",
                justifyContent: "flex-end",
                gap: 8,
              }}
            >
              <button
                onClick={() => setAiOpen(false)}
                disabled={aiLoading}
                style={{ padding: "8px 12px", borderRadius: 8, border: "1px solid #ddd", background: "#fff" }}
              >
                취소
              </button>
              <button
                onClick={submitAiSchedule}
                disabled={aiLoading}
                style={{ padding: "8px 12px", borderRadius: 8, border: "none", background: "#4f46e5", color: "#fff" }}
              >
                {aiLoading ? "전송 중…" : "선택 전송"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatRoom;
