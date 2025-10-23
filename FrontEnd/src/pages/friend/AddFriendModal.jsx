// 친구 추가 모달
import { useState } from "react";
import "./AddFriendModal.css";

const AddFriendModal = ({ onClose = () => {}, onAdd = () => {} }) => {
  const [email, setEmail] = useState("");

  const handleAdd = () => {
    onAdd({ email });
    onClose();
  };

  return (
    <div className="addfriend-backdrop" onClick={onClose}>
      <div className="addfriend-modal" onClick={(e) => e.stopPropagation()}>
        <div className="addfriend-head">
          <strong>친구 추가</strong>
          <button className="addfriend-btn" onClick={onClose} aria-label="닫기">
            닫기
          </button>
        </div>
        <div className="addfriend-field">
          <label>이메일</label>
          <input
            className="addfriend-input"
            placeholder="friend@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div className="addfriend-actions">
          <button className="addfriend-btn" onClick={onClose}>
            취소
          </button>
          <button
            className="addfriend-btn addfriend-btn--primary"
            onClick={handleAdd}
          >
            추가
          </button>
        </div>
      </div>
    </div>
  );
};

export default AddFriendModal;
