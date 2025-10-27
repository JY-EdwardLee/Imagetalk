// 초대 모달
import "./InviteModal.css";

const mockInvites = [
  {
    id: 1,
    channel: "프로젝트 A",
    from: "리더",
    message: "A 채널에 초대되었습니다.",
  },
  {
    id: 2,
    channel: "채널-디자인",
    from: "디자이너",
    message: "디자인 채널 참여 요청",
  },
];

const InviteModal = ({ onClose = () => {} }) => {
  return (
    <div className="invite-backdrop" onClick={onClose}>
      <div className="invite-modal" onClick={(e) => e.stopPropagation()}>
        <div className="invite-modal__head">
          <strong>채널 초대 알림</strong>
          <button onClick={onClose} aria-label="닫기">
            닫기
          </button>
        </div>
        <div className="invite-modal__list">
          {mockInvites.map((inv) => (
            <div key={inv.id} className="invite-modal__item">
              <div className="invite-modal__item__channel">{inv.channel}</div>
              <div className="invite-modal__item__message">
                {inv.message} · 보낸 사람: {inv.from}
              </div>
              <div className="invite-modal__item__actions">
                <button className="invite-modal__item__actions__accept">
                  수락
                </button>
                <button className="invite-modal__item__actions__reject">
                  거절
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default InviteModal;
