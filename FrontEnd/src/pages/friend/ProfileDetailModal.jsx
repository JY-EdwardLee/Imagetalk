// 프로필 상세보기 (나, 친구)
import ProfileImage from "../../components/ProfileImage";
import "./ProfileDetailModal.css";
import { useState } from "react";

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
  onDeleteSelf = () => {},
  onDeleteFriend = () => {},
  onStartDM = () => {},
}) => {
  const email = user?.email || user?.user_info?.email || "";
  const name = user?.name || "";
  const nickname = user?.nickname || name;
  const currentImage = user?.profile_image || "";
  const language = user?.language || "ko";

  // 편집 상태(본인일 때만 사용)
  const [editNickname, setEditNickname] = useState(nickname);
  const [editEmail, setEditEmail] = useState(email);
  const [image, setImage] = useState(currentImage);
  const [isEditingEmail, setIsEditingEmail] = useState(false);
  const [editLanguage, setEditLanguage] = useState(language);

  const onPickFile = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      // 결과는 data URL (base64), 새로고침 후에도 유지 가능
      if (typeof reader.result === "string") setImage(reader.result);
    };
    reader.readAsDataURL(file);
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
              name={isSelf ? editNickname : nickname}
              src={isSelf ? image : currentImage}
              size={96}
            />
            {isSelf ? (
              <input
                className="profiledetail__input"
                placeholder="닉네임"
                value={editNickname}
                onChange={(e) => setEditNickname(e.target.value)}
                style={{ textAlign: "center" }}
              />
            ) : (
              <div style={{ fontWeight: 700 }}>{nickname}</div>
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

          <Row label="이메일">
            {isSelf ? (
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  flex: 1,
                }}
              >
                {isEditingEmail ? (
                  <input
                    className="profiledetail__input"
                    placeholder="이메일"
                    value={editEmail}
                    onChange={(e) => setEditEmail(e.target.value)}
                    style={{ flex: 1 }}
                  />
                ) : (
                  <span>{editEmail}</span>
                )}
                <button
                  className="profiledetail__btn"
                  onClick={() => {
                    if (isEditingEmail) {
                      setIsEditingEmail(false);
                    } else {
                      setIsEditingEmail(true);
                    }
                  }}
                  style={{
                    padding: "4px 8px",
                    fontSize: "12px",
                    minWidth: "auto",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                  aria-label="이메일 수정"
                >
                  {isEditingEmail ? (
                    "✓"
                  ) : (
                    <svg
                      width="12"
                      height="12"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <path d="M12 20h9M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
                    </svg>
                  )}
                </button>
              </div>
            ) : (
              email
            )}
          </Row>

          {/* 언어 */}
          <Row label="언어">
            {isSelf ? (
              <select
                className="profiledetail__input"
                value={editLanguage}
                onChange={(e) => setEditLanguage(e.target.value)}
                style={{ width: 160 }}
              >
                <option value="ko">한국어</option>
                <option value="en">English</option>
                <option value="ja">日本語</option>
                <option value="zh">中文</option>
              </select>
            ) : (
              <span>{language}</span>
            )}
          </Row>

          {isSelf ? (
            <div className="profiledetail__actions">
              <button
                className="profiledetail__btn profiledetail__btn--primary"
                onClick={() =>
                  onSaveSelf({
                    nickname: editNickname,
                    email: editEmail,
                    language: editLanguage,
                    profile_image: image,
                  })
                }
              >
                저장
              </button>
              <button
                className="profiledetail__btn"
                style={{ color: "#e53935", borderColor: "#e53935" }}
                onClick={() => onDeleteSelf()}
              >
                회원 탈퇴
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
                onClick={() => onDeleteFriend(user?.friend_id)}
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
