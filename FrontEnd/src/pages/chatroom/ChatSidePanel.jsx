import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import { useScheduleStore } from "../../store/scheduleStore";
import { leaveProject, transferOwnership, getMembers, kickMember } from "../../apis/chatApi";
import ParticipantList from "./ParticipantList";
import InviteModal from "./InviteModal";
import "./ChatSidePanel.css";

const ChatSidePanel = ({
  open,
  onClose,
  projectId,
  participants = [],
  myUserId,
  isDirectMessage = false,
  projectImages = [], // 프로젝트별 이미지 데이터 prop 추가
}) => {
  const navigate = useNavigate();
  const removeChat = useChatStore((s) => s.removeChat);
  const chats = useChatStore((s) => s.chats);
  const removeSchedulesByProject = useScheduleStore(
    (s) => s.removeSchedulesByProject,
  );
  const computedOwnerId = useMemo(() => {
    // 1) 채팅 메타데이터에서 우선 확인
    try {
      const chat = useChatStore.getState().chats?.find?.(
        (c) => String(c.id) === String(projectId),
      );
      const metaOwner =
        chat?.owner_id ?? chat?.ownerId ?? chat?.created_by ?? chat?.creator_id;
      if (Number.isFinite(Number(metaOwner))) return Number(metaOwner);
    } catch {
      // ignore errors when finding owner from chat metadata
    }

    // 2) 참여자 플래그 기반으로 식별
    const owner = participants.find(
      (p) =>
        p?.isOwner === true ||
        p?.is_owner === true ||
        (typeof p?.role === "string" && p.role.toLowerCase() === "owner") ||
        p?.role === "OWNER" ||
        p?.member_role === "OWNER",
    );
    if (owner) return owner.user_id ?? owner.id;

    // 3) 일부 API에서 각 participant에 owner_id가 실려오는 경우
    const hinted = participants.find((p) => Number.isFinite(Number(p?.owner_id)))?.owner_id;
    if (Number.isFinite(Number(hinted))) return Number(hinted);
    return undefined;
  }, [participants, projectId]);
  const [ownerIdOverride, setOwnerIdOverride] = useState(undefined);
  const [participantsOverride, setParticipantsOverride] = useState(undefined);
  const effectiveOwnerId = ownerIdOverride ?? computedOwnerId;
  const isIamOwner = effectiveOwnerId === myUserId;
  const panelRef = useRef(null);

  const goStorage = () => navigate(`/chat/${projectId}/storage`);
  const goDaily = () => {
    if (!Number.isFinite(projectId)) return;
    navigate(`/chat/${projectId}/daily`);
  };

  // Context menu state for participant actions
  const [ctxMenu, setCtxMenu] = useState(null); // {x,y,user}
  const [ctxLoading, setCtxLoading] = useState(false);
  // Close context menu on outside click / other context menu
  useEffect(() => {
    if (!ctxMenu) return;
    const handleDown = (e) => {
      const menuEl = document.querySelector('.chatpanel__ctx');
      if (menuEl && menuEl.contains(e.target)) return;
      setCtxMenu(null);
    };
    const handleContext = (e) => {
      const menuEl = document.querySelector('.chatpanel__ctx');
      if (menuEl && menuEl.contains(e.target)) return;
      setCtxMenu(null);
    };
    window.addEventListener('mousedown', handleDown, true);
    window.addEventListener('contextmenu', handleContext, true);
    return () => {
      window.removeEventListener('mousedown', handleDown, true);
      window.removeEventListener('contextmenu', handleContext, true);
    };
  }, [ctxMenu]);
  
  // Invite modal state
  const [showInviteModal, setShowInviteModal] = useState(false);

  const handleParticipantContext = (e, user) => {
    e.preventDefault();
    // DM 방은 컨텍스트 비활성
    if (isDirectMessage) return;
    // 방장이 아닐 경우 비활성
    if (!isIamOwner) return;
    // 자기 자신은 비활성 (id 또는 user_id 모두 체크)
    const uid = Number(user?.user_id ?? user?.id);
    if (Number(myUserId) === uid) return;
    setCtxMenu({ x: e.clientX, y: e.clientY, user });
  };

  const delegateOwner = async (user) => {
    if (!user) return;
    if (ctxLoading) return;
    const targetId = Number(user.user_id ?? user.id);
    if (!Number.isFinite(targetId)) return;
    const ok = window.confirm(`${user.nickname || user.name || '사용자'}님에게 방장 권한을 위임하시겠습니까?`);
    if (!ok) return;
    try {
      setCtxLoading(true);
      const res = await transferOwnership(projectId, targetId);
      // 로컬 스토어 업데이트: 방장 변경 반영
      try {
        useChatStore.getState().updateOwnership?.(projectId, targetId);
      } catch {}
      // 즉시 UI 반영을 위해 로컬 override 설정
      setOwnerIdOverride(targetId);
      // 백엔드 최신 상태로 참가자 목록 재동기화 (낙관적 렌더링 후 확인)
      try {
        const data = await getMembers(projectId);
        // 다양한 응답 형태를 보정하여 participants 배열 생성
        const raw = data?.members || data?.project_members || data?.participants || data || [];
        const normalized = Array.isArray(raw)
          ? raw.map((m) => {
              const u = m.user || m.profile || m.user_info || m;
              return {
                user_id: u?.user_id ?? u?.id ?? m.user_id ?? m.id,
                role: m.role || u?.role || m.member_role,
                member_role: m.member_role || m.role || u?.member_role,
                nickname: u?.nickname || u?.name || "",
                name: u?.name || u?.nickname || "",
                profile_image: u?.profile_image || u?.avatarUrl || "",
              };
            })
          : [];
        useChatStore.getState().setChatParticipants?.(projectId, normalized);
        setParticipantsOverride(normalized);
      } catch {}
      const msg = res?.message || "방장 권한이 위임되었습니다.";
      alert(msg);
    } catch (error) {
      const errMsg = error?.response?.data?.message || "방장 위임에 실패했습니다.";
      alert(errMsg);
    } finally {
      setCtxLoading(false);
      setCtxMenu(null);
    }
  };
  const kickUser = async (user) => {
    if (!user) return;
    if (ctxLoading) return;
    const targetId = Number(user.user_id ?? user.id);
    if (!Number.isFinite(targetId)) return;
    const ok = window.confirm(`${user.nickname || user.name || '사용자'}님을 강퇴하시겠습니까?`);
    if (!ok) return;
    try {
      setCtxLoading(true);
      const res = await kickMember(projectId, targetId);
      const msg = res?.message || "강퇴되었습니다.";
      // 내가 강퇴 대상인 경우: 채팅방 제거 및 이동
      if (Number(targetId) === Number(myUserId)) {
        try {
          useChatStore.getState().removeChat?.(projectId);
        } catch {}
        alert(msg);
        onClose?.();
        navigate("/chatlist", { replace: true });
        return;
      }
      // 상대 강퇴: 로컬에서 제거 후 서버 멤버 재조회로 정합성 확보
      try {
        useChatStore.getState().removeParticipant?.(projectId, targetId);
      } catch {}
      try {
        const data = await getMembers(projectId);
        const raw = data?.members || data?.project_members || data?.participants || data || [];
        const normalized = Array.isArray(raw)
          ? raw.map((m) => {
              const u = m.user || m.profile || m.user_info || m;
              return {
                user_id: u?.user_id ?? u?.id ?? m.user_id ?? m.id,
                role: m.role || u?.role || m.member_role,
                member_role: m.member_role || m.role || u?.member_role,
                nickname: u?.nickname || u?.name || "",
                name: u?.name || u?.nickname || "",
                profile_image: u?.profile_image || u?.avatarUrl || "",
              };
            })
          : [];
        useChatStore.getState().setChatParticipants?.(projectId, normalized);
      } catch {}
      alert(msg);
    } catch (error) {
      const errMsg = error?.response?.data?.message || "강퇴에 실패했습니다.";
      alert(errMsg);
    } finally {
      setCtxLoading(false);
      setCtxMenu(null);
    }
  };

  const handleInviteSuccess = async () => {
    // 성공 후 즉시 멤버 재조회로 반영
    try {
      const data = await getMembers(projectId);
      const raw = data?.members || data?.project_members || data?.participants || data || [];
      const normalized = Array.isArray(raw)
        ? raw.map((m) => {
            const u = m.user || m.profile || m.user_info || m;
            return {
              user_id: u?.user_id ?? u?.id ?? m.user_id ?? m.id,
              role: m.role || u?.role || m.member_role,
              member_role: m.member_role || m.role || u?.member_role,
              nickname: u?.nickname || u?.name || "",
              name: u?.name || u?.nickname || "",
              profile_image: u?.profile_image || u?.avatarUrl || "",
            };
          })
        : [];
      useChatStore.getState().setChatParticipants?.(projectId, normalized);
      setParticipantsOverride(normalized);
    } catch {}
    alert("사용자가 성공적으로 초대되었습니다.");
  };

  const handleLeave = async () => {
    const ok = window.confirm(
      "방을 나가면 주고받은 대화 내용과 이미지, 일정이 모두 사라집니다. 정말 나가시겠습니까?",
    );
    if (!ok) return;

    try {
      // API 호출하여 서버에서 참여자 제거
      // JWT 토큰은 쿠키에서 자동으로 전송되므로 userId는 불필요
      await leaveProject(null, projectId);

      // 스토어에서 정리
      removeChat(projectId);
      removeSchedulesByProject(projectId);

      onClose?.();
      navigate("/chatlist", { replace: true });
    } catch (error) {
      console.error("방 나가기 실패:", error);
      const errorMsg = error.response?.data?.message || "방 나가기에 실패했습니다.";
      alert(errorMsg);
    }
  };

  // Prefer store participants for immediate UI updates and subscribe to changes
  const displayedParticipants = useMemo(() => {
    try {
      if (Array.isArray(participantsOverride)) return participantsOverride;
      const chat = (chats || []).find((c) => String(c.id) === String(projectId));
      return Array.isArray(chat?.participants) ? chat.participants : participants;
    } catch {
      return participants;
    }
  }, [chats, projectId, participants, participantsOverride]);

  return (
    <>
      {open && <div className="chatpanel__backdrop" onClick={onClose} />}
      <aside
        className={`chatpanel ${open ? "chatpanel--open" : ""}`}
        ref={panelRef}
      >
        <div className="chatpanel__header">
          <button
            className="chatpanel__back"
            onClick={onClose}
            aria-label="close"
          >
            ‹
          </button>
        </div>

        <div className="chatpanel__files">
          <div className="chatpanel__files-head">
            <div className="chatpanel__section-title">파일</div>
            <button
              className="chatpanel__files-more"
              onClick={goStorage}
              aria-label="open storage"
            >
              ›
            </button>
          </div>
          <div className="chatpanel__thumbs">
            {[...(projectImages || [])]
              .filter((img) => Number(img.project_id) === Number(projectId))
              .sort((a, b) => {
                const ta = new Date(a.created_at || 0).getTime();
                const tb = new Date(b.created_at || 0).getTime();
                return tb - ta;
              })
              .slice(0, 4)
              .map((img) => (
                <div
                  key={img.id}
                  className="chatpanel__thumb"
                  onClick={goStorage}
                >
                  <img
                    className="chatpanel__thumb-img"
                    src={img.dataUrl || img.file_url}
                    alt="thumb"
                  />
                </div>
              ))}
          </div>
        </div>

        {(Number.isFinite(projectId) || isDirectMessage) && (
          <div className="chatpanel__section">
            <div className="chatpanel__section-header">
              <div className="chatpanel__section-title">일정</div>
              <button
                className="chatpanel__files-more"
                onClick={goDaily}
                disabled={!Number.isFinite(projectId)}
                aria-label="open daily"
              >
                ›
              </button>
            </div>
          </div>
        )}

        <div className="chatpanel__section chatpanel__section--no-border">
          <div className="chatpanel__section-header">
            <div className="chatpanel__section-title">대화 상대</div>
            {!isDirectMessage && projectId && Number.isFinite(projectId) && (
              <button
                className="chatpanel__invite-btn"
                onClick={() => setShowInviteModal(true)}
                aria-label="invite users"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  role="img"
                  aria-hidden="true"
                  focusable="false"
                >
                  <path d="M16 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2" />
                  <circle cx="9" cy="7" r="4" />
                  <line x1="20" y1="8" x2="20" y2="14" />
                  <line x1="23" y1="11" x2="17" y2="11" />
                </svg>
              </button>
            )}
          </div>
          <ParticipantList
            participants={displayedParticipants}
            onContextMenu={handleParticipantContext}
            ownerId={effectiveOwnerId}
            isDirectMessage={isDirectMessage}
            myUserId={myUserId}
          />
        </div>

        <button className="chatpanel__leave" onClick={handleLeave}>
          채팅 나가기
        </button>

        {ctxMenu && (
          <div
            className="chatpanel__ctx"
            style={{ left: ctxMenu.x, top: ctxMenu.y }}
            onClick={(e) => e.stopPropagation()}
          >
            <button
              className="chatpanel__ctx-item"
              onClick={() => delegateOwner(ctxMenu.user)}
            >
              방장 위임
            </button>
            <div className="chatpanel__divider" />
            <button
              className="chatpanel__ctx-item"
              onClick={() => kickUser(ctxMenu.user)}
            >
              강퇴
            </button>
          </div>
        )}
        
        <InviteModal
          open={showInviteModal}
          onClose={() => setShowInviteModal(false)}
          projectId={projectId}
          currentMembers={displayedParticipants}
          onInviteSuccess={handleInviteSuccess}
        />
      </aside>
    </>
  );
};

export default ChatSidePanel;
