// 채팅 생성 모달 (2단계)
import { useMemo, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useUserStore } from "../../store/userStore";
import { useAuthStore } from "../../store/auth";
import ProfileImage from "../../components/ProfileImage";
import "./ProjectCreateModal.css";
import { getFriendList } from "../../apis/friendApi";

const ProjectCreateModal = ({ onClose = () => {}, onCreate = () => {} }) => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1); // 1: 기본정보, 2: 초대
  const [name, setName] = useState("");
  const [isPrivate, setIsPrivate] = useState(true); // 초대받은 사람만 (UI only)
  const [showPublicWarning, setShowPublicWarning] = useState(false);

  // 초대 단계 상태
  const friends = useUserStore((s) => s.friends);
  const setFriends = useUserStore((s) => s.setFriends);
  const meIdStore = useUserStore((s) => s.me?.user_id);
  const meIdAuth = useAuthStore((s) => s.user?.user_id);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState([]); // user_id[]
  const [emailInput, setEmailInput] = useState("");
  const [participantEmails, setParticipantEmails] = useState([]); // string[]

  const filteredFriends = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!Array.isArray(friends)) return [];
    if (!q) return friends;
    return friends.filter(
      (f) =>
        (f.nickname || f.name || "").toLowerCase().includes(q) ||
        (f.email || "").toLowerCase().includes(q),
    );
  }, [friends, query]);

  useEffect(() => {
    if (step !== 2) return;
    if (Array.isArray(friends) && friends.length > 0) return;
    (async () => {
      try {
        const uid = meIdAuth || meIdStore || Number(localStorage.getItem("user_me_id"));
        if (!uid) return;
        const res = await getFriendList(uid);
        const raw = Array.isArray(res?.friends) ? res.friends : [];
        const list = raw
          .map((item) => {
            const u = item?.user || item?.friend || item?.profile || item?.user_info;
            if (u) return u;
            if (item && (item.user_id || item.email || item.name || item.nickname)) {
              return {
                user_id: item.user_id ?? item.id,
                email: item.email,
                name: item.name,
                nickname: item.nickname ?? item.name,
                profile_image: item.profile_image ?? item.avatarUrl,
              };
            }
            return null;
          })
          .filter(Boolean);
        setFriends(list);
      } catch {
        /* noop */
      }
    })();
  }, [step, friends, meIdAuth, meIdStore, setFriends]);

  const toggleSelect = (uid) => {
    if (selected.length + participantEmails.length >= 10 && !selected.includes(uid)) {
      return; // 이미 최대 인원 도달 시 추가 불가
    }
    setSelected((prev) =>
      prev.includes(uid) ? prev.filter((x) => x !== uid) : [...prev, uid],
    );
  };

  const addEmail = () => {
    const v = emailInput.trim();
    if (!v) return;
    if (selected.length + participantEmails.length >= 10) {
      return; // 이미 최대 인원 도달 시 추가 불가
    }
    // 이메일 형식 검사
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!re.test(v)) {
      alert("올바른 이메일 형식이 아닙니다.");
      return;
    }
    // 친구 리스트에 이미 있는 이메일인지 검사
    if (friends.some((f) => f.email?.toLowerCase() === v.toLowerCase())) {
      alert("친구 목록에 이미 있는 이메일입니다.");
      return;
    }
    // 이미 추가된 이메일인지 검사
    if (participantEmails.includes(v)) {
      alert("이미 추가된 이메일입니다.");
      return;
    }
    setParticipantEmails((prev) => [...prev, v]);
    setEmailInput("");
  };

  const removeEmail = (v) => {
    setParticipantEmails((prev) => prev.filter((x) => x !== v));
  };

  const canCreate = name.trim().length > 0;
  const totalInviteCount = selected.length + participantEmails.length;
  const canInvite = totalInviteCount > 0 && totalInviteCount <= 9;
  const inviteLimitWarning =
    totalInviteCount > 8 ? "채팅방 최대인원은 10명입니다" : null;
  const atLimit = totalInviteCount >= 9;

  const submitCreate = async (withInvites) => {
    // 선택된 친구들의 이메일을 수집
    const selectedEmails = selected
      .map((uid) => friends.find((f) => f.user_id === uid)?.email)
      .filter(Boolean);
    const emails = withInvites ? [...participantEmails, ...selectedEmails] : [];
    try {
      const result = await onCreate({
        name: name.trim(),
        description: "", // UI에 없으므로 빈 문자열 전송
        participant_emails: emails,
      });
      // 성공 시 project_id로 이동
      if (result?.project_id) {
        navigate(`/chat/${result.project_id}`, { state: { title: name.trim() } });
      }
      onClose();
    } catch (e) {
      // 에러는 호출한 쪽에서 처리하거나, 여기서 처리 가능
      console.error("생성 실패", e);
    }
  };

  const handleCreateClick = () => {
    if (!canCreate) return;
    if (isPrivate) {
      setStep(2);
    } else {
      submitCreate(false);
    }
  };

  return (
    <div className="project-modal__backdrop" onClick={onClose}>
      <div className="project-modal" onClick={(e) => e.stopPropagation()}>
        <div className="project-modal__head">
          <div style={{ flex: 1 }}>
            <strong style={{ marginTop: 5, fontSize: 14 }}>
              {step === 1 ? "채널 생성" : "멤버를 초대하세요."}
            </strong>
            {step === 1 && (
              <h3
                style={{
                  fontSize: 12,
                  color: "#666",
                  marginTop: 10,
                  fontWeight: "normal",
                }}
              >
                채널을 생성하여, 멤버들과 어디서든 피드백을 시작해보세요.
              </h3>
            )}
          </div>
          <button
            className="project-modal__close"
            onClick={onClose}
            aria-label="닫기"
          >
            ✕
          </button>
        </div>

        {step === 1 && (
          <div className="project-modal__form">
            <div className="project-modal__field">
              <label className="project-modal__label">채널 이름</label>
              <input
                className="project-modal__input"
                placeholder="채널 이름을 입력해주세요."
                value={name}
                maxLength={100}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div className="project-modal__field">
              <label className="project-modal__label">공개설정</label>
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                  fontSize: 12,
                  marginLeft: 13,
                }}
              >
                <label
                  style={{ display: "flex", alignItems: "center", gap: 8 }}
                >
                  <input
                    type="checkbox"
                    checked={!isPrivate}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setShowPublicWarning(true);
                        setIsPrivate(true);
                      }
                    }}
                  />
                  아무나 참여 가능
                </label>
                {showPublicWarning && (
                  <div style={{ color: "#ef4444", marginLeft: 26, fontSize: 12 }}>
                    추후 구현 예정입니다.
                  </div>
                )}
                <label
                  style={{ display: "flex", alignItems: "center", gap: 8 }}
                >
                  <input
                    type="checkbox"
                    checked={isPrivate}
                    onChange={(e) => setIsPrivate(e.target.checked)}
                  />
                  초대받은 사람만
                </label>
              </div>
            </div>

            <div className="project-modal__actions project-modal__actions--step1">
              <button className="project-modal__btn" onClick={onClose}>
                취소
              </button>
              <button
                className="project-modal__btn project-modal__btn--primary"
                onClick={handleCreateClick}
                disabled={!canCreate}
              >
                생성하기
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="project-modal__form">
            <div className="project-modal__field">
              <label className="project-modal__label">이메일</label>
              <input
                className="project-modal__input project-modal__input--step2"
                placeholder="초대할 멤버의 이메일을 입력해주세요."
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && addEmail()}
                disabled={atLimit}
              />
            </div>

            {participantEmails.length > 0 && (
              <div className="project-modal__field">
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  <label className="project-modal__label" style={{ margin: 0 }}>초대내역</label>
                  {atLimit && (
                    <span style={{ fontSize: 12, color: "#ef4444" }}>채팅방에 9명까지만 초대할 수 있습니다.</span>
                  )}
                </div>
                <div className="invite-list">
                  {participantEmails.map((em) => (
                    <span key={em} className="invite-chip">
                      {em}
                      <button
                        className="chip-x"
                        onClick={() => removeEmail(em)}
                      >
                        ✕
                      </button>
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="project-modal__friends">
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  marginBottom: 8,
                }}
              >
                <label className="project-modal__label" style={{ margin: 0 }}>
                  친구 선택
                </label>
                <div style={{ fontSize: 12, color: "#666" }}>
                  선택 {selected.length}명
                </div>
              </div>
              <input
                className="project-modal__input project-modal__input--step2"
                placeholder="이름/이메일 검색"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <div className="project-modal__friends-scroll">
                <div
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: 6,
                    marginTop: 10,
                    overflowY: "auto",
                    maxHeight: 300,
                  }}
                >
                  {filteredFriends.map((f) => {
                    const sel = selected.includes(f.user_id);
                    return (
                      <button
                        type="button"
                        key={f.user_id}
                        onClick={() => {
                          if (!sel && atLimit) return; // 최대 인원 시 새 선택 금지
                          toggleSelect(f.user_id);
                        }}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: 10,
                          padding: 8,
                          borderRadius: 10,
                          border: sel ? "2px solid #d3dbf8" : "1px solid #ddd",
                          background: sel ? "#EEF2FF" : "#fff",
                          cursor: !sel && atLimit ? "not-allowed" : "pointer",
                          opacity: !sel && atLimit ? 0.6 : 1,
                          textAlign: "left",
                        }}
                      >
                        <ProfileImage
                          name={f.nickname || f.name}
                          src={f.profile_image || ""}
                          size={28}
                        />
                        <div style={{ textAlign: "left", overflow: "hidden" }}>
                          <div
                            style={{
                              fontSize: 13,
                              fontWeight: 600,
                              whiteSpace: "nowrap",
                              textOverflow: "ellipsis",
                              overflow: "hidden",
                            }}
                          >
                            {f.nickname || f.name}
                          </div>
                          <div
                            style={{
                              fontSize: 11,
                              color: "#777",
                              whiteSpace: "nowrap",
                              textOverflow: "ellipsis",
                              overflow: "hidden",
                            }}
                          >
                            {f.email || ""}
                          </div>
                        </div>
                      </button>
                    );
                  })}
                  {filteredFriends.length === 0 && (
                    <div
                      style={{
                        fontSize: 12,
                        textAlign: "center",
                        color: "#888",
                        padding: 16,
                      }}
                    >
                      친구가 없습니다
                    </div>
                  )}
                </div>
              </div>
            </div>

            <div
              className="project-modal__actions project-modal__actions--step2"
              style={{ justifyContent: "space-between" }}
            >
              <div>
                <button
                  className="project-modal__btn"
                  onClick={() => setStep(1)}
                >
                  ← 뒤로가기
                </button>
              </div>
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "flex-end",
                  gap: 6,
                }}
              >
                {inviteLimitWarning && (
                  <div style={{ fontSize: 12, color: "#ef4444" }}>
                    {inviteLimitWarning}
                  </div>
                )}
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    className="project-modal__btn project-modal__btn--primary"
                    onClick={() => submitCreate(true)}
                    disabled={!canInvite}
                  >
                    초대
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ProjectCreateModal;
