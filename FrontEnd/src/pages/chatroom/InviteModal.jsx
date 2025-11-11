import { useState, useEffect } from "react";
import { getFriends } from "../../apis/chatApi";
import "./InviteModal.css";

const InviteModal = ({ 
  open, 
  onClose, 
  projectId, 
  currentMembers = [], 
  onInviteSuccess 
}) => {
  const [friends, setFriends] = useState([]);
  const [emailInput, setEmailInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedFriends, setSelectedFriends] = useState(new Set());

  useEffect(() => {
    if (open) {
      fetchFriends();
      setEmailInput("");
      setSelectedFriends(new Set());
      setError("");
    }
  }, [open]);

  const fetchFriends = async () => {
    try {
      // Get current user ID from store or localStorage
      const userId = localStorage.getItem("userId") || sessionStorage.getItem("userId");
      if (!userId) return;
      
      const response = await getFriends(userId);
      console.log("Friends API response:", response); // Debug log
      
      // Handle different possible response structures
      let friendsList = [];
      if (response?.friends && Array.isArray(response.friends)) {
        friendsList = response.friends;
      } else if (response?.data?.friends && Array.isArray(response.data.friends)) {
        friendsList = response.data.friends;
      } else if (Array.isArray(response)) {
        friendsList = response;
      } else if (response?.data && Array.isArray(response.data)) {
        friendsList = response.data;
      }
      
      console.log("Processed friends list:", friendsList); // Debug log
      setFriends(friendsList);
    } catch (error) {
      console.error("친구 목록 조회 실패:", error);
      setError("친구 목록을 불러올 수 없습니다.");
    }
  };

  const isAlreadyMember = (email) => {
    return currentMembers.some(member => 
      member.email === email || member.user_email === email
    );
  };

  const wouldExceedLimit = () => {
    const totalAfterInvite = currentMembers.length + selectedFriends.size + 
      (emailInput.trim() ? 1 : 0);
    return totalAfterInvite > 10;
  };

  const handleFriendToggle = (friend) => {
    if (isAlreadyMember(friend.email)) {
      setError("이미 참여 중인 사용자입니다.");
      return;
    }

    const newSelected = new Set(selectedFriends);
    if (newSelected.has(friend.id)) {
      newSelected.delete(friend.id);
    } else {
      if (currentMembers.length + newSelected.size + 1 > 10) {
        setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
        return;
      }
      newSelected.add(friend.id);
    }
    
    setSelectedFriends(newSelected);
    setError("");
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

    if (wouldExceedLimit()) {
      setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const { inviteUserToProject } = await import("../../apis/chatApi");
      await inviteUserToProject(projectId, email);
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
    if (selectedFriends.size === 0) {
      setError("초대할 친구를 선택해주세요.");
      return;
    }

    if (wouldExceedLimit()) {
      setError("채팅방은 최대 10명까지 참여할 수 있습니다.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const { inviteUserToProject } = await import("../../apis/chatApi");
      
      // 선택된 친구들 순차적으로 초대
      for (const friendId of selectedFriends) {
        const friend = friends.find(f => f.id === friendId);
        if (friend) {
          await inviteUserToProject(projectId, friend.email);
        }
      }

      setSelectedFriends(new Set());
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
            <h4>친구 목록</h4>
            <div className="invite-modal__friends">
              {friends.length === 0 ? (
                <p className="invite-modal__empty">초대 가능한 친구가 없습니다.</p>
              ) : (
                friends.map((friend) => {
                  const isMember = isAlreadyMember(friend.email);
                  const isSelected = selectedFriends.has(friend.id);
                  
                  return (
                    <div
                      key={friend.id}
                      className={`invite-modal__friend ${
                        isMember ? "invite-modal__friend--disabled" : ""
                      } ${isSelected ? "invite-modal__friend--selected" : ""}`}
                      onClick={() => !isMember && handleFriendToggle(friend)}
                    >
                      <img
                        src={friend.profile_image || "/default-avatar.png"}
                        alt={friend.name || friend.nickname}
                        className="invite-modal__friend-avatar"
                      />
                      <div className="invite-modal__friend-info">
                        <div className="invite-modal__friend-name">
                          {friend.name || friend.nickname}
                        </div>
                        <div className="invite-modal__friend-email">
                          {friend.email}
                        </div>
                      </div>
                      {isMember && (
                        <span className="invite-modal__friend-badge">참여중</span>
                      )}
                      {isSelected && !isMember && (
                        <span className="invite-modal__friend-check">✓</span>
                      )}
                    </div>
                  );
                })
              )}
            </div>
            {selectedFriends.size > 0 && (
              <button
                className="invite-modal__invite-btn"
                onClick={handleFriendInvite}
                disabled={loading}
              >
                {loading ? "초대 중..." : `선택된 친구 ${selectedFriends.size}명 초대`}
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
              />
              <button
                className="invite-modal__invite-btn"
                onClick={handleEmailInvite}
                disabled={loading}
              >
                {loading ? "초대 중..." : "초대"}
              </button>
            </div>
          </div>

          {error && (
            <div className="invite-modal__error">
              {error}
            </div>
          )}

          <div className="invite-modal__info">
            <p>• 현재 참여자: {currentMembers.length}/10명</p>
            <p>• DM 채팅방에는 초대할 수 없습니다</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default InviteModal;
