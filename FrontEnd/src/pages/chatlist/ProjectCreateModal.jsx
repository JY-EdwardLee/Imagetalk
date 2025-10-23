// 채팅 생성 모달
import { useState } from "react";
import "./ProjectCreateModal.css";

const ProjectCreateModal = ({ onClose = () => {}, onCreate = () => {} }) => {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [isPrivate, setIsPrivate] = useState(true);
  const [maxMembers, setMaxMembers] = useState(10);
  const [email, setEmail] = useState("");

  const handleCreate = () => {
    const cappedMax = Math.min(Number(maxMembers) || 10, 10);
    onCreate({
      name: name.trim(),
      description: description.trim() || undefined,
      is_private: !!isPrivate,
      max_members: cappedMax,
      email: email.trim() || undefined,
    });
    onClose();
  };

  return (
    <div className="project-modal__backdrop" onClick={onClose}>
      <div className="project-modal" onClick={(e) => e.stopPropagation()}>
        <div className="project-modal__head">
          <strong>프로젝트 생성</strong>
          <button
            className="project-modal__btn"
            onClick={onClose}
            aria-label="닫기"
          >
            닫기
          </button>
        </div>
        <div className="project-modal__form">
          <div className="project-modal__field">
            <label className="project-modal__label">프로젝트 이름</label>
            <input
              className="project-modal__input"
              placeholder="예) 이미지톡 프로젝트"
              value={name}
              maxLength={100}
              onChange={(e) => setName(e.target.value)}
            />
          </div>

          <div className="project-modal__field">
            <label className="project-modal__label">설명</label>
            <textarea
              className="project-modal__input"
              placeholder="프로젝트 설명을 입력하세요"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          <div className="project-modal__field">
            <label className="project-modal__label">비공개</label>
            <input
              type="checkbox"
              className="project-modal__input"
              checked={isPrivate}
              onChange={(e) => setIsPrivate(e.target.checked)}
            />
          </div>

          <div className="project-modal__field">
            <label className="project-modal__label">최대 인원(최대 10명)</label>
            <input
              type="number"
              className="project-modal__input"
              min={1}
              max={10}
              value={maxMembers}
              onChange={(e) => setMaxMembers(e.target.value)}
            />
          </div>

          <div className="project-modal__field">
            <label className="project-modal__label">초대할 친구 이메일</label>
            <input
              className="project-modal__input"
              placeholder="friend@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <span className="project-modal__hint">
              또는 아래에서 친구 목록에서 선택하도록 개선 예정
            </span>
          </div>

          <div className="project-modal__friends">
            친구 목록 영역(추후 연동)
          </div>

          <div className="project-modal__actions">
            <button className="project-modal__btn" onClick={onClose}>
              취소
            </button>
            <button
              className="project-modal__btn project-modal__btn--primary"
              onClick={handleCreate}
            >
              생성
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProjectCreateModal;
