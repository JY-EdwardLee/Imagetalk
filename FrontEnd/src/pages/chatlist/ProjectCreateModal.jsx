// 채팅 생성 모달
import { useMemo, useState } from "react";
import { useUserStore } from "../../store/userStore";
import ProfileImage from "../../components/ProfileImage";
import "./ProjectCreateModal.css";

const ProjectCreateModal = ({ onClose = () => {}, onCreate = () => {} }) => {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [isPrivate, setIsPrivate] = useState(true);
  const [maxMembers, setMaxMembers] = useState(10);
  const [email, setEmail] = useState("");
  const friends = useUserStore((s) => s.friends);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState([]); // user_id[]

  const filteredFriends = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!Array.isArray(friends)) return [];
    if (!q) return friends;
    return friends.filter((f) =>
      (f.nickname || f.name || "").toLowerCase().includes(q) ||
      (f.email || "").toLowerCase().includes(q),
    );
  }, [friends, query]);

  const toggleSelect = (uid) => {
    setSelected((prev) =>
      prev.includes(uid) ? prev.filter((x) => x !== uid) : [...prev, uid],
    );
  };

  const handleCreate = () => {
    const cappedMax = Math.min(Number(maxMembers) || 10, 10);
    onCreate({
      name: name.trim(),
      description: description.trim() || undefined,
      is_private: !!isPrivate,
      max_members: cappedMax,
      email: email.trim() || undefined,
      invited_user_ids: selected,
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
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
              <label className="project-modal__label" style={{ margin: 0 }}>친구 선택</label>
              <div style={{ fontSize: 12, color: "#666" }}>선택 {selected.length}명</div>
            </div>
            <input
              className="project-modal__input"
              placeholder="이름/이메일 검색"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8, marginTop: 10, maxHeight: 220, overflowY: "auto" }}>
              {filteredFriends.map((f) => {
                const sel = selected.includes(f.user_id);
                return (
                  <button
                    type="button"
                    key={f.user_id}
                    onClick={() => toggleSelect(f.user_id)}
                    className="project-modal__friendchip"
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 8,
                      padding: 8,
                      borderRadius: 10,
                      border: sel ? "2px solid #4f46e5" : "1px solid #ddd",
                      background: sel ? "#eef2ff" : "#fff",
                      cursor: "pointer",
                    }}
                  >
                    <ProfileImage name={f.nickname || f.name} src={f.profile_image || ""} size={28} />
                    <div style={{ textAlign: "left", overflow: "hidden" }}>
                      <div style={{ fontSize: 13, fontWeight: 600, whiteSpace: "nowrap", textOverflow: "ellipsis", overflow: "hidden" }}>
                        {f.nickname || f.name}
                      </div>
                      <div style={{ fontSize: 11, color: "#777", whiteSpace: "nowrap", textOverflow: "ellipsis", overflow: "hidden" }}>
                        {f.email || ""}
                      </div>
                    </div>
                  </button>
                );
              })}
              {filteredFriends.length === 0 && (
                <div style={{ gridColumn: "1 / -1", textAlign: "center", color: "#888", padding: 16 }}>
                  친구가 없습니다
                </div>
              )}
            </div>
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
