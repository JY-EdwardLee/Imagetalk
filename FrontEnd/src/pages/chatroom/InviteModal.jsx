import { useState, useEffect, useMemo } from "react";
import { useUserStore } from "../../store/userStore";
import { useAuthStore } from "../../store/auth";
import { useChatStore } from "../../store/chatStore";
import ProfileImage from "../../components/ProfileImage";
import "./InviteModal.css";
import { getFriendList } from "../../apis/friendApi";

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
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedFriends, setSelectedFriends] = useState([]); // user_id[]
  const [participantEmails, setParticipantEmails] = useState([]); // string[]
  const addMessage = useChatStore((s) => s.addMessage);

  useEffect(() => {
    if (open) {
      setEmailInput("");
      setSelectedFriends([]);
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

  const addEmail = () => {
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
    setParticipantEmails((prev) => [...prev, v]);
    setEmailInput("");
    setError("");
  };

  const removeEmail = (v) => {
    setParticipantEmails((prev) => prev.filter((x) => x !== v));
  };

  const handleEmailInvite = async () => {
    const email = emailInput.trim();
    if (!email) {
      setError("이메일을 입력해주세요.");
      return;
    }

    if (!email.includes("@")) {
      setError("유효한 이메일 주소를 입력해주세요.");
      return;
    }

    if (isAlreadyMember(email)) {
      setError("이미 참여 중인 사용자입니다.");
      return;
    }

    if (wouldExceedLimit(1)) {
      setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const { inviteUserToProject } = await import("../../apis/chatApi");
      await inviteUserToProject(projectId, email);
      // 시스템 메시지: 초대한 사람 -> 초대받은 사람
      try {
        const me = useUserStore.getState().me || {};
        const authUser = useAuthStore.getState().user || {};
        const inviterName = me.nickname || me.name || authUser.nickname || authUser.name || "사용자";
        const inviteeLabel = email;
        const now = new Date().toISOString();
        addMessage(projectId, {
          message_id: Date.now(),
          project_id: Number(projectId),
          sender_id: null,
          content: `${inviterName}님이 ${inviteeLabel}님을 초대했습니다.`,
          message_type: "SYSTEM",
          canvas_id: null,
          created_at: now,
          updated_at: now,
        });
      } catch (_) {}
      setEmailInput("");
      onInviteSuccess?.();
      onClose?.();
    } catch (error) {
      const errorMsg = error.response?.data?.message || "초대에 실패했습니다.";
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleFriendInvite = async () => {
    if (!selectedFriends || selectedFriends.length === 0) {
      setError("초대할 친구를 선택해주세요.");
      return;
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
      // 초대 실행 및 시스템 메시지 생성
      const me = useUserStore.getState().me || {};
      const authUser = useAuthStore.getState().user || {};
      const inviterName = me.nickname || me.name || authUser.nickname || authUser.name || "사용자";
      for (const em of allEmails) {
        await inviteUserToProject(projectId, em);
        // 초대받은 사용자 이름/닉네임 찾기 (없으면 이메일 표시)
        const f = list.find((x) => (x.email || "").toLowerCase() === (em || "").toLowerCase());
        const inviteeLabel = f?.nickname || f?.name || em;
        const now = new Date().toISOString();
        try {
          addMessage(projectId, {
            message_id: Date.now() + Math.floor(Math.random() * 1000),
            project_id: Number(projectId),
            sender_id: null,
            content: `${inviterName}님이 ${inviteeLabel}님을 초대했습니다.`,
            message_type: "SYSTEM",
            canvas_id: null,
            created_at: now,
            updated_at: now,
          });
        } catch (_) {}
      }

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

  return (
    <div className="invite-modal__overlay" onClick={onClose}>
      <div className="invite-modal" onClick={(e) => e.stopPropagation()}>
        <div className="invite-modal__header">
          <h3>채팅방 초대</h3>
          <button className="invite-modal__close" onClick={onClose}>
            ×
          </button>
        </div>

        <div className="invite-modal__content">
          <div className="invite-modal__section">
            <h4>친구 선택</h4>
            <input
              className="invite-modal__email-input"
              placeholder="이름/이메일 검색"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <div className="invite-modal__friends" style={{ padding: 8 }}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8 }}>
                {filteredFriends.map((f) => {
                  const uid = f.user_id || f.id;
                  const sel = selectedFriends.includes(uid);
                  const isMember = isAlreadyMember(f.email);
                  return (
                    <button
                      type="button"
                      key={uid}
                      onClick={() => !isMember && handleFriendToggle(f)}
                      className="invite-modal__friend-chip"
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                        padding: 8,
                        borderRadius: 10,
                        border: sel ? "2px solid #d3dbf8" : "1px solid #ddd",
                        background: isMember ? "#f3f4f6" : sel ? "#EEF2FF" : "#fff",
                        cursor: isMember ? "not-allowed" : "pointer",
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
                  <div style={{ fontSize: 12, gridColumn: "1 / -1", textAlign: "center", color: "#888", padding: 16 }}>
                    친구가 없습니다
                  </div>
                )}
              </div>
            </div>
            {selectedFriends.length > 0 && (
              <button className="invite-modal__invite-btn" onClick={handleFriendInvite} disabled={loading}>
                {loading ? "초대 중..." : `선택된 친구 ${selectedFriends.length}명 초대`}
              </button>
            )}
          </div>

          <div className="invite-modal__divider" />

          <div className="invite-modal__section">
            <h4>이메일로 초대</h4>
            <div className="invite-modal__email-form">
              <input
                type="email"
                placeholder="초대할 사용자의 이메일을 입력하세요"
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                className="invite-modal__email-input"
                disabled={loading}
                onKeyDown={(e) => e.key === "Enter" && addEmail()}
              />
              <button className="invite-modal__invite-btn" onClick={addEmail} disabled={loading}>
                추가
              </button>
            </div>
            {participantEmails.length > 0 && (
              <div style={{ marginTop: 10 }}>
                <div className="invite-modal__friends" style={{ padding: 8 }}>
                  {participantEmails.map((em) => (
                    <span key={em} className="invite-chip" style={{ display: "inline-flex", alignItems: "center", gap: 6, padding: "6px 10px", borderRadius: 999, background: "#EEF2FF", border: "1px solid #d3dbf8", margin: 4 }}>
                      {em}
                      <button className="chip-x" onClick={() => removeEmail(em)} style={{ border: 0, background: "transparent", cursor: "pointer" }}>✕</button>
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {error && (
            <div className="invite-modal__error">
              {error}
            </div>
          )}

          <div className="invite-modal__info">
            <p>• 현재 참여자: {currentMembers.length}/10명</p>
            <p>• 남은 초대 가능 인원: {availableSlots}명</p>
            <p>• DM 채팅방에는 초대할 수 없습니다</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default InviteModal;
