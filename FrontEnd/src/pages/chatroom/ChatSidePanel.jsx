import { useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import { useScheduleStore } from "../../store/scheduleStore";
import { leaveProject } from "../../apis/chatApi";
import ParticipantList from "./ParticipantList";
import InviteModal from "./InviteModal";
import "./ChatSidePanel.css";

const ChatSidePanel = ({
  open,
  onClose,
  title,
  projectId,
  participants = [],
  myUserId,
  isDirectMessage = false,
}) => {
  const navigate = useNavigate();
  const removeChat = useChatStore((s) => s.removeChat);
  const storageImages = useChatStore((s) => s.storageImages);
  const removeSchedulesByProject = useScheduleStore(
    (s) => s.removeSchedulesByProject,
  );
  const ownerId = useMemo(() => {
    // 다양한 방식으로 방장 ID 확인
    const owner = participants.find(
      (p) =>
        p.isOwner ||
        p.role === "owner" ||
        p.is_owner ||
        p.user_id === participants[0]?.owner_id ||
        p.id === participants[0]?.owner_id,
    );
    return owner?.id || owner?.user_id;
  }, [participants]);
  const isIamOwner = ownerId === myUserId;
  const panelRef = useRef(null);

  const goStorage = () => {
    if (!isDirectMessage && projectId) {
      navigate(`/chat/${projectId}/storage`);
    }
  };
  const goSchedule = () => {
    if (!isDirectMessage && projectId) {
      navigate(`/chat/${projectId}/daily`);
    }
  };

  // Context menu state for participant actions
  const [ctxMenu, setCtxMenu] = useState(null); // {x,y,user}
  
  // Invite modal state
  const [showInviteModal, setShowInviteModal] = useState(false);

  const handleParticipantContext = (e, user) => {
    e.preventDefault();
    if (!isIamOwner || user.id === myUserId) return; // only room owner, not self
    setCtxMenu({ x: e.clientX, y: e.clientY, user });
  };

  const delegateOwner = (user) => {
    // TODO: hook to API
    alert(`${user.name}님에게 방장 위임`);
    setCtxMenu(null);
  };
  const kickUser = (user) => {
    // TODO: hook to API
    alert(`${user.name}님 강퇴`);
    setCtxMenu(null);
  };

  const handleInviteSuccess = () => {
    // Show success message and let the parent component handle refresh
    // This could be enhanced with proper state management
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
            {[...(storageImages || [])]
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
                    src={img.file_url || img.dataUrl}
                    alt="thumb"
                  />
                </div>
              ))}
          </div>
        </div>

        {!isDirectMessage && (
          <div className="chatpanel__schedule">
            <div className="chatpanel__schedule-head">
              <div className="chatpanel__section-title">일정</div>
              <button
                className="chatpanel__schedule-more"
                onClick={goSchedule}
                aria-label="open schedule"
              >
                ›
              </button>
            </div>
          </div>
        )}

        <div className="chatpanel__section">
          <div className="chatpanel__section-header">
            <div className="chatpanel__section-title">대화 상대</div>
            {!isDirectMessage && (
              <button
                className="chatpanel__invite-btn"
                onClick={() => setShowInviteModal(true)}
                aria-label="invite users"
              >
                초대하기
              </button>
            )}
          </div>
          <ParticipantList
            participants={participants}
            onContextMenu={handleParticipantContext}
            ownerId={ownerId}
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
          currentMembers={participants}
          onInviteSuccess={handleInviteSuccess}
        />
      </aside>
    </>
  );
};

export default ChatSidePanel;
