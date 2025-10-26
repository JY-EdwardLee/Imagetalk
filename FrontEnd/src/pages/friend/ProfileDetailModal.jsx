// 프로필 상세보기 (나, 친구)
import ProfileImage from "../../components/ProfileImage";
import "./ProfileDetailModal.css";
import { useEffect, useState } from "react";

const Row = ({ label, children }) => (
  <div className="profiledetail__row">
    <div style={{ fontWeight: 700 }}>{label}</div>
    <div>{children}</div>
  </div>
);

const ProfileDetailModal = ({
  user,
  isSelf = false,
  onClose = () => {},
  onSaveSelf = () => {},
  onDeleteFriend = () => {},
  onStartDM = () => {},
}) => {
  const email = user?.email || "";
  const name = user?.name || "";
  const currentAvatar = user?.avatar || "";

  // 편집 상태(본인일 때만 사용)
  const [editName, setEditName] = useState(name);
  const [avatar, setAvatar] = useState(currentAvatar);
  const [objectURL, setObjectURL] = useState("");

  useEffect(() => {
    return () => {
      if (objectURL) URL.revokeObjectURL(objectURL);
    };
  }, [objectURL]);

  const onPickFile = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    setAvatar(url);
    // 기존 URL 정리
    if (objectURL) URL.revokeObjectURL(objectURL);
    setObjectURL(url);
  };

  return (
    <div className="profiledetail-backdrop" onClick={onClose}>
      <div className="profiledetail" onClick={(e) => e.stopPropagation()}>
        <div className="profiledetail__head">
          <strong>프로필 상세</strong>
          <button
            className="profiledetail__btn"
            onClick={onClose}
            aria-label="닫기"
          >
            닫기
          </button>
        </div>
        <div className="profiledetail__body">
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 8,
            }}
          >
            <ProfileImage
              name={isSelf ? editName : name}
              src={isSelf ? avatar : currentAvatar}
              size={96}
            />
            {isSelf ? (
              <input
                className="profiledetail__input"
                placeholder="닉네임"
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
                style={{ textAlign: "center" }}
              />
            ) : (
              <div style={{ fontWeight: 700 }}>{name}</div>
            )}
            {isSelf && (
              <label
                className="profiledetail__btn"
                style={{ cursor: "pointer" }}
              >
                이미지 선택
                <input
                  type="file"
                  accept="image/*"
                  onChange={onPickFile}
                  style={{ display: "none" }}
                />
              </label>
            )}
          </div>

          <Row label="이메일">{email}</Row>

          {isSelf ? (
            <div className="profiledetail__actions">
              <button className="profiledetail__btn">비밀번호 변경하기</button>
              <button
                className="profiledetail__btn profiledetail__btn--primary"
                onClick={() => onSaveSelf({ name: editName, avatar })}
              >
                저장
              </button>
            </div>
          ) : (
            <div className="profiledetail__actions">
              <button
                className="profiledetail__btn profiledetail__btn--primary"
                onClick={() => onStartDM(user)}
              >
                1:1 대화 시작
              </button>
              <button
                className="profiledetail__btn"
                style={{ color: "#e53935", borderColor: "#e53935" }}
                onClick={() => onDeleteFriend(user?.id)}
              >
                친구 삭제
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ProfileDetailModal;
