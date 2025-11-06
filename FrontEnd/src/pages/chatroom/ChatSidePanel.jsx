import { useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import ParticipantList from "./ParticipantList";
import "./ChatSidePanel.css";

const ChatSidePanel = ({
  open,
  onClose,
  title,
  projectId,
  participants = [],
  myUserId,
}) => {
  const navigate = useNavigate();
  const removeChat = useChatStore((s) => s.removeChat);
  const storageImages = useChatStore((s) => s.storageImages);
  const ownerId = useMemo(
    () => participants.find((p) => p.isOwner)?.id,
    [participants],
  );
  const isIamOwner = ownerId === myUserId;
  const panelRef = useRef(null);

  const goStorage = () => navigate(`/chat/${projectId}/storage`);

  // Context menu state for participant actions
  const [ctxMenu, setCtxMenu] = useState(null); // {x,y,user}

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

  const handleLeave = () => {
    const ok = window.confirm(
      "방을 나가면 주고받은 대화 내용과 이미지가 사라집니다. 정말 나가시겠습니까?",
    );
    if (!ok) return;
    removeChat(projectId);
    onClose?.();
    navigate("/", { replace: true });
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
            <button className="chatpanel__files-more" onClick={goStorage} aria-label="open storage">›</button>
          </div>
          <div className="chatpanel__thumbs">
            {(() => {
              const imgs = ([...(storageImages || [])]
                .filter((img) => Number(img.project_id) === Number(projectId))
                .sort((a, b) => {
                  const ta = new Date(a.created_at || 0).getTime();
                  const tb = new Date(b.created_at || 0).getTime();
                  return tb - ta;
                })
                .slice(0, 4));
              const pads = Math.max(0, 4 - imgs.length);
              const items = [...imgs, ...Array.from({ length: pads }).map((_, i) => ({ __placeholder: true, id: `ph-${i}` }))];
              return items.map((img) => (
                <div key={img.id} className={`chatpanel__thumb${img.__placeholder ? ' chatpanel__thumb--placeholder' : ''}`} onClick={goStorage}>
                  {!img.__placeholder && (
                    <img
                      className="chatpanel__thumb-img"
                      src={img.file_url || img.dataUrl}
                      alt="thumb"
                    />
                  )}
                </div>
              ));
            })()}
          </div>
        </div>

        <div className="chatpanel__section">
          <div className="chatpanel__section-title">대화 상대</div>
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
      </aside>
    </>
  );
};

export default ChatSidePanel;
