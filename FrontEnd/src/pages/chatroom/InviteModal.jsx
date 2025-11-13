import { useState, useEffect, useMemo } from "react";
import { useUserStore } from "../../store/userStore";
import { useAuthStore } from "../../store/auth";
import { useChatStore } from "../../store/chatStore";
import ProfileImage from "../../components/ProfileImage";
import "./InviteModal.css";
import "../chatlist/ProjectCreateModal.css";
import { getFriendList, searchUserByEmail } from "../../apis/friendApi";

const InviteModal = ({ 
  open, 
  onClose, 
  projectId, 
  currentMembers = [], 
  onInviteSuccess 
}) => {
  const storeFriends = useUserStore((s) => s.friends);
  const storeMeId = useUserStore((s) => s.me?.user_id);
  const authUserId = useAuthStore((s) => s.user?.user_id);
  
  const [query, setQuery] = useState("");
  const [emailInput, setEmailInput] = useState("");
  // email autocomplete
  const DOMAIN_OPTIONS = [
    "@naver.com",
    "@gmail.com",
    "@daum.net",
    "@hanmail.net",
    "@yahoo.com",
    "@outlook.com",
    "@nate.com",
    "@kakao.com",
  ];
  const [showDomainList, setShowDomainList] = useState(false);
  const [domainItems, setDomainItems] = useState(DOMAIN_OPTIONS);
  const [domainActive, setDomainActive] = useState(-1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedFriends, setSelectedFriends] = useState([]); // user_id[]
  const [participantEmails, setParticipantEmails] = useState([]); // string[]
  const addMessage = useChatStore((s) => s.addMessage);

  useEffect(() => {
    if (open) {
      setEmailInput("");
      setSelectedFriends([]);
      setParticipantEmails([]);
      setError("");
      // Ensure friends are loaded into the store (so user doesn't have to visit FriendPage first)
      (async () => {
        try {
          if (!Array.isArray(storeFriends) || storeFriends.length === 0) {
            const myId = authUserId || storeMeId || Number(localStorage.getItem("user_me_id"));
            if (!myId) return;
            const res = await getFriendList(myId);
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
            try {
              useUserStore.getState().setFriends(list);
              // Optionally cache profiles for quick lookup
              list.forEach((f) => useUserStore.getState().cacheProfile?.(f));
            } catch {
              /* ignore store errors */
            }
          }
        } catch (e) {
          console.warn("[InviteModal] 친구 목록 자동 로드 실패", e);
        }
      })();
    }
  }, [open, storeFriends]);

  const availableSlots = Math.max(0, 10 - (Array.isArray(currentMembers) ? currentMembers.length : 0));

  const memberEmails = useMemo(() => {
    try {
      return new Set(
        (Array.isArray(currentMembers) ? currentMembers : [])
          .map((m) => (m.email || m.user_email || "").toLowerCase())
          .filter(Boolean),
      );
    } catch {
      return new Set();
    }
  }, [currentMembers]);

  const memberIds = useMemo(() => {
    try {
      return new Set(
        (Array.isArray(currentMembers) ? currentMembers : [])
          .map((m) => Number(m.user_id ?? m.id))
          .filter((v) => Number.isFinite(v)),
      );
    } catch {
      return new Set();
    }
  }, [currentMembers]);

  const filteredFriends = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = Array.isArray(storeFriends) ? storeFriends : [];
    if (!Array.isArray(list)) return [];
    const base = list.filter((f) => {
      const fid = Number(f.user_id ?? f.id);
      const fem = (f.email || "").toLowerCase();
      if (memberIds.has(fid)) return false;
      if (fem && memberEmails.has(fem)) return false;
      return true;
    });
    if (!q) return base;
    return base.filter((f) =>
      (f.nickname || f.name || "").toLowerCase().includes(q) ||
      (f.email || "").toLowerCase().includes(q)
    );
  }, [storeFriends, query, memberIds, memberEmails]);

  const isAlreadyMember = (email) => {
    return currentMembers.some(member => 
      member.email === email || member.user_email === email
    );
  };

  const wouldExceedLimit = (extraCount = 0) => {
    const selecting = Array.isArray(selectedFriends) ? selectedFriends.length : 0;
    const emails = participantEmails.length;
    return selecting + emails + extraCount > availableSlots;
  };

  const handleFriendToggle = (friend) => {
    if (isAlreadyMember(friend.email)) {
      setError("이미 참여 중인 사용자입니다.");
      return;
    }
    const friendId = friend.user_id || friend.id;
    const isSelected = selectedFriends.includes(friendId);
    if (isSelected) {
      setSelectedFriends(selectedFriends.filter((id) => id !== friendId));
      setError("");
      return;
    }
    if (wouldExceedLimit(1)) {
      setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
      return;
    }
    setSelectedFriends([...selectedFriends, friendId]);
    setError("");
  };

  const addEmail = async () => {
    const v = emailInput.trim();
    if (!v) return;
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!re.test(v)) {
      setError("올바른 이메일 형식이 아닙니다.");
      return;
    }
    if (storeFriends.some?.((f) => (f.email || "").toLowerCase() === v.toLowerCase())) {
      setError("친구 목록에 이미 있는 이메일입니다.");
      return;
    }
    if (participantEmails.includes(v)) {
      setError("이미 추가된 이메일입니다.");
      return;
    }
    if (wouldExceedLimit(1)) {
      setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
      return;
    }
    // 실제 존재하는 이메일인지 검사
    try {
      await searchUserByEmail(v);
    } catch (e) {
      setError("존재하지 않는 이메일입니다");
      return;
    }
    setParticipantEmails((prev) => [...prev, v]);
    setEmailInput("");
    setError("");
  };

  const removeEmail = (v) => {
    setParticipantEmails((prev) => prev.filter((x) => x !== v));
  };

  const handleInviteAll = async () => {
    if (!selectedFriends || selectedFriends.length === 0) {
      // 이메일만으로 초대하는 경우 허용
      if (participantEmails.length === 0) {
        setError("초대할 대상을 추가해주세요.");
        return;
      }
    }

    if (wouldExceedLimit(0)) {
      setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const { inviteUserToProject } = await import("../../apis/chatApi");
      // 선택된 친구들 이메일 수집 후 순차 초대
      const list = Array.isArray(storeFriends) ? storeFriends : [];
      const selectedEmails = selectedFriends
        .map((uid) => list.find((f) => (f.user_id || f.id) === uid)?.email)
        .filter(Boolean);
      const allEmails = [...selectedEmails, ...participantEmails];
      // 로컬 SYSTEM 메시지 생성 제거: 서버 메시지만 표시
      const me = useUserStore.getState().me || {};
      const authUser = useAuthStore.getState().user || {};
      const inviterName = me.nickname || me.name || authUser.nickname || authUser.name || "사용자";
      for (const em of allEmails) {
        await inviteUserToProject(projectId, em);
        // 초대받은 사용자 이름/닉네임 찾기 (없으면 이메일 표시)
        const f = list.find((x) => (x.email || "").toLowerCase() === (em || "").toLowerCase());
        const inviteeLabel = f?.nickname || f?.name || em;
        const now = new Date().toISOString();
      }

      // Optimistic: update participants locally so the list reflects immediately
      try {
        const chats = useChatStore.getState().chats || [];
        const chat = chats.find((c) => Number(c.id) === Number(projectId));
        const current = Array.isArray(chat?.participants) ? chat.participants : [];
        const existingEmails = new Set(current.map((p) => (p.email || '').toLowerCase()));
        const list = Array.isArray(storeFriends) ? storeFriends : [];
        const toAdd = allEmails
          .filter((em) => !!em && !existingEmails.has(String(em).toLowerCase()))
          .map((em) => {
            const f = list.find((x) => (x.email || '').toLowerCase() === String(em).toLowerCase());
            return {
              user_id: f?.user_id ?? f?.id ?? Date.now(),
              role: 'MEMBER',
              member_role: 'MEMBER',
              nickname: f?.nickname || f?.name || em,
              name: f?.name || f?.nickname || em,
              email: em,
              profile_image: f?.profile_image || '',
            };
          });
        if (toAdd.length > 0) {
          useChatStore.getState().setChatParticipants?.(projectId, [...current, ...toAdd]);
        }
      } catch {}

      setSelectedFriends([]);
      setParticipantEmails([]);
      onInviteSuccess?.();
      onClose?.();
    } catch (error) {
      const errorMsg = error.response?.data?.message || "초대에 실패했습니다.";
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  if (!open) return null;

  // step2-like computed flags
  const totalInviteCount = selectedFriends.length + participantEmails.length;
  const atLimit = totalInviteCount >= availableSlots;
  const inviteLimitWarning = totalInviteCount > Math.max(0, availableSlots - 1)
    ? "채팅방 최대인원은 10명입니다"
    : null;

  return (
    <div className="project-modal__backdrop" onClick={onClose}>
      <div className="project-modal" onClick={(e) => e.stopPropagation()}>
        <div className="project-modal__head">
          <div style={{ flex: 1 }}>
            <strong style={{ marginTop: 5, fontSize: 14 }}>멤버를 초대하세요.</strong>
          </div>
          <button className="project-modal__close" onClick={onClose} aria-label="닫기">✕</button>
        </div>

        <div className="project-modal__form">
          <div className="project-modal__field">
            <label className="project-modal__label">이메일</label>
            <div style={{ position: "relative" }}>
              <input
                className="project-modal__input project-modal__input--step2"
                placeholder="초대할 멤버의 이메일을 입력해주세요."
                value={emailInput}
                onChange={(e) => {
                  const v = e.target.value;
                  setEmailInput(v);
                  if (error) setError("");
                  const at = v.indexOf("@");
                  const local = at >= 0 ? v.slice(0, at) : v;
                  const typed = at >= 0 ? v.slice(at) : "";
                  if (local && !v.endsWith(" ")) {
                    const items = DOMAIN_OPTIONS.filter((d) =>
                      typed ? d.startsWith(typed.toLowerCase()) : true,
                    );
                    setDomainItems(items);
                    setShowDomainList(items.length > 0);
                    setDomainActive(-1);
                  } else {
                    setShowDomainList(false);
                    setDomainActive(-1);
                  }
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (!showDomainList || domainActive < 0)) {
                    addEmail();
                    return;
                  }
                  if (!showDomainList || domainItems.length === 0) return;
                  if (e.key === "ArrowDown") {
                    e.preventDefault();
                    setDomainActive((prev) => {
                      const next = prev + 1;
                      return next >= domainItems.length ? 0 : next;
                    });
                  } else if (e.key === "ArrowUp") {
                    e.preventDefault();
                    setDomainActive((prev) => {
                      const next = prev - 1;
                      return next < 0 ? domainItems.length - 1 : next;
                    });
                  } else if (e.key === "Enter") {
                    const at = emailInput.indexOf("@");
                    const local = at >= 0 ? emailInput.slice(0, at) : emailInput;
                    if (domainActive >= 0 && local) {
                      e.preventDefault();
                      const domain = domainItems[domainActive];
                      setEmailInput(local + domain);
                      setShowDomainList(false);
                    }
                  } else if (e.key === "Escape") {
                    setShowDomainList(false);
                  }
                }}
                onBlur={() => setTimeout(() => setShowDomainList(false), 100)}
                onFocus={() => {
                  const v = emailInput;
                  const at = v.indexOf("@");
                  const local = at >= 0 ? v.slice(0, at) : v;
                  const typed = at >= 0 ? v.slice(at) : "";
                  if (local) {
                    const items = DOMAIN_OPTIONS.filter((d) => (typed ? d.startsWith(typed.toLowerCase()) : true));
                    setDomainItems(items);
                    setShowDomainList(items.length > 0);
                  }
                }}
                disabled={atLimit || loading}
              />
              {showDomainList && domainItems.length > 0 && (
                <ul
                  style={{
                    position: "absolute",
                    left: 0,
                    right: 0,
                    top: "100%",
                    marginTop: 4,
                    background: "#fff",
                    border: "1px solid #e5e7eb",
                    borderRadius: 6,
                    boxShadow: "0 6px 20px rgba(0,0,0,0.08)",
                    zIndex: 20,
                    listStyle: "none",
                    padding: 4,
                    maxHeight: 200,
                    overflowY: "auto",
                    fontSize: 12,
                  }}
                >
                  {domainItems.map((d, idx) => {
                    const at = emailInput.indexOf("@");
                    const local = at >= 0 ? emailInput.slice(0, at) : emailInput;
                    return (
                      <li
                        key={d}
                        onMouseDown={(e) => e.preventDefault()}
                        onClick={() => {
                          if (!local) return;
                          setEmailInput(local + d);
                          setShowDomainList(false);
                        }}
                        style={{
                          padding: "8px 10px",
                          borderRadius: 4,
                          cursor: "pointer",
                          background: idx === domainActive ? "#f3f4f6" : "transparent",
                        }}
                      >
                        {local}
                        <span style={{ color: "#6b7280" }}>{d}</span>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
            {error && (
              <div style={{ color: "#ef4444", fontSize: 12, marginTop: 6 }}>{error}</div>
            )}
          </div>

          {participantEmails.length > 0 && (
            <div className="project-modal__field">
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <label className="project-modal__label" style={{ margin: 0 }}>초대내역</label>
                {atLimit && (
                  <span style={{ fontSize: 12, color: "#ef4444" }}>채팅방 최대인원은 10명입니다</span>
                )}
              </div>
              <div className="invite-list">
                {participantEmails.map((em) => (
                  <span key={em} className="invite-chip">
                    {em}
                    <button className="chip-x" onClick={() => removeEmail(em)}>✕</button>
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
              {/* <div style={{ fontSize: 12, color: "#666" }}>
                선택 {selectedFriends.length}명 / 가능 {availableSlots}명
              </div> */}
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
                  const uid = f.user_id || f.id;
                  const sel = selectedFriends.includes(uid);
                  const isMember = isAlreadyMember(f.email);
                  const disabled = (!sel && atLimit) || isMember;
                  return (
                    <button
                      type="button"
                      key={uid}
                      onClick={() => {
                        if (disabled) return;
                        handleFriendToggle(f);
                      }}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 10,
                        padding: 8,
                        borderRadius: 10,
                        border: sel ? "2px solid #d3dbf8" : "1px solid #ddd",
                        background: sel ? "#EEF2FF" : isMember ? "#f3f4f6" : "#fff",
                        cursor: disabled ? "not-allowed" : "pointer",
                        opacity: disabled ? 0.6 : 1,
                        textAlign: "left",
                      }}
                    >
                      <ProfileImage name={f.nickname || f.name} src={f.profile_image || ""} size={28} />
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
                    초대 가능한 친구가 없습니다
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
              <button className="project-modal__btn" onClick={onClose}>
                닫기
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
                <div style={{ fontSize: 12, color: "#ef4444" }}>{inviteLimitWarning}</div>
              )}
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  className="project-modal__btn project-modal__btn--primary"
                  onClick={handleInviteAll}
                  disabled={loading || totalInviteCount === 0 || totalInviteCount > availableSlots}
                >
                  초대
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default InviteModal;
