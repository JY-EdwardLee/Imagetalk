// 친구페이지 & 마이페이지
import { useMemo, useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import { useUserStore } from "../../store/userStore";
import ProfileImage from "../../components/ProfileImage";
import ListSearchBar from "./ListSearchBar";
import FriendList from "./FriendList";
import ProfileDetailModal from "./ProfileDetailModal";
import "./FriendPage.css";
import { userApi } from "../../apis/totalGetApi.js";
import {
  deleteCurrentUser,
  logout as apiLogout,
  updateCurrentUser,
} from "../../apis/authApi.js";
import { useAuthStore } from "../../store/auth";
import {
  getFriendList,
  requestFriend,
  deleteFriend as apiDeleteFriend,
  getReceivedFriendRequests,
  getRequestedFriendRequests,
  acceptFriend,
  rejectFriend,
  cancelFriendRequest,
} from "../../apis/friendApi";
import { ensureDirectChat } from "../../apis/chatApi";
// chatApi의 getUserInfo는 사용하지 않음. 프로필은 /query/users/{user_id} 사용

const FriendPage = () => {
  const navigate = useNavigate();
  const ensureDMChat = useChatStore((s) => s.ensureDMChat);
  const setChatParticipants = useChatStore((s) => s.setChatParticipants);
  const updateChatName = useChatStore((s) => s.updateChatName);
  const chats = useChatStore((s) => s.chats);
  // 내 프로필: 전역 userStore에서 user_id만 가져옴
  const meId = useUserStore((s) => s.me?.user_id);
  const setMeFull = useUserStore((s) => s.setMeFull);
  const setAuthUser = useAuthStore((s) => s.setUser);
  const clientLogout = useAuthStore((s) => s.logout);
  const cacheProfile = useUserStore((s) => s.cacheProfile);
  const addFriendStore = useUserStore((s) => s.addFriend);
  const storeFriends = useUserStore((s) => s.friends);
  const setFriends = useUserStore((s) => s.setFriends);
  const removeFriendStore = useUserStore((s) => s.removeFriend);

  const [friends, setFriendsLocal] = useState(storeFriends);
  const [myProfile, setMyProfile] = useState(null);
  const [receivedRequests, setReceivedRequests] = useState([]);
  const [sentRequests, setSentRequests] = useState([]);
  const [addEmail, setAddEmail] = useState("");
  const [addEmailError, setAddEmailError] = useState("");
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

  // friends API 응답을 평탄화하여 사용자 객체에 friend_id를 주입
  const flattenFriend = useCallback(
    (item) => {
      if (!item) return null;
      // 이미 평탄화된 형태
      if ((item.user_id ?? item.id) && item.friend_id != null) return item;
      const fid = item.friend_id ?? item.id; // relation id 후보
      let userObj = null;
      // 일반 케이스: user / friend / profile / user_info 등의 필드에 사용자 객체가 올 수 있음
      userObj =
        item.user || item.friend || item.profile || item.user_info || null;
      // 요청자/수신자 객체가 각각 오는 경우 처리
      if (!userObj && (item.requester || item.receiver)) {
        const myId = Number(meId);
        const req = item.requester;
        const rec = item.receiver;
        const reqId = Number(req?.user_id ?? req?.id ?? item.requester_id);
        const recId = Number(rec?.user_id ?? rec?.id ?? item.receiver_id);
        if (Number.isFinite(myId)) {
          if (Number.isFinite(reqId) && reqId !== myId) userObj = req;
          else if (Number.isFinite(recId) && recId !== myId) userObj = rec;
        }
        if (!userObj) userObj = req || rec || null;
      }
      // 필드가 낱개로 오는 경우 처리
      if (
        !userObj &&
        (item.user_id || item.email || item.name || item.nickname)
      ) {
        userObj = {
          user_id: item.user_id ?? item.id,
          email: item.email,
          name: item.name,
          nickname: item.nickname ?? item.name,
          profile_image: item.profile_image ?? item.avatarUrl,
        };
      }
      return userObj ? { ...userObj, friend_id: fid } : null;
    },
    [meId],
  );

  // 이메일 유효성 검사
  const validateEmail = (email) => {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
  };

  // 친구 목록 새로고침
  const refreshFriends = async () => {
    try {
      const res = await getFriendList(meId);
      const raw = Array.isArray(res?.friends) ? res.friends : [];
      const list = raw.map(flattenFriend).filter(Boolean);
      setFriends(list);
      setFriendsLocal(list);
      list.forEach((f) => {
        cacheProfile?.(f);
        addFriendStore?.(f);
      });
    } catch (e) {
      console.error(e);
    }
  };

  // 받은 요청 새로고침
  const refreshReceived = async () => {
    setLoadingReceived(true);
    try {
      const res = await getReceivedFriendRequests(meId);
      const list = Array.isArray(res?.received_requests)
        ? res.received_requests
        : [];
      setReceivedRequests(list);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingReceived(false);
    }
  };

  // 보낸 요청 새로고침
  const refreshSent = async () => {
    setLoadingSent(true);
    try {
      const res = await getRequestedFriendRequests(meId);
      const list = Array.isArray(res?.requested_requests)
        ? res.requested_requests
        : [];
      setSentRequests(list);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingSent(false);
    }
  };

  // 친구 요청 수락
  const handleAccept = async (friend_id) => {
    if (!friend_id) return;
    try {
      await acceptFriend(friend_id);
      await Promise.all([refreshFriends(), refreshReceived()]);
      window.alert("친구 요청을 수락했어요.");
    } catch (e) {
      console.error(e);
      window.alert(e?.message || "친구 요청 수락 실패");
    }
  };

  // 친구 요청 거절
  const handleReject = async (friend_id) => {
    if (!friend_id) return;
    try {
      await rejectFriend(friend_id);
      await refreshReceived();
      window.alert("친구 요청을 거절했어요.");
    } catch (e) {
      console.error(e);
      window.alert(e?.message || "친구 요청 거절 실패");
    }
  };

  // 보낸 요청 취소
  const handleCancel = async (friend_id) => {
    if (!friend_id) return;
    // 낙관적 제거
    const prev = sentRequests;
    setSentRequests(prev.filter((r) => r.friend_id !== friend_id));
    try {
      await cancelFriendRequest(friend_id);
      // 서버 상태 동기화 (백그라운드 성격)
      await refreshSent();
      window.alert("보낸 친구 요청을 취소했어요.");
    } catch (e) {
      console.error(e);
      // 실패 시 롤백
      setSentRequests(prev);
      window.alert(e?.message || "친구 요청 취소 실패");
    }
  };

  // 친구 추가
  const handleAddFriend = async () => {
    if (!addEmail) {
      setAddEmailError("이메일을 입력해주세요.");
      return;
    }
    if (!validateEmail(addEmail)) {
      setAddEmailError("올바른 이메일 형식이 아닙니다.");
      return;
    }

    // 이미 친구인지 확인
    const alreadyFriend = friends.some(
      (f) => f.email?.toLowerCase() === addEmail.toLowerCase(),
    );
    if (alreadyFriend) {
      setAddEmailError("이미 친구입니다");
      return;
    }

    // 이미 보낸 요청인지 확인
    const alreadySent = sentRequests.some(
      (r) => r.receiver?.email?.toLowerCase() === addEmail.toLowerCase(),
    );
    if (alreadySent) {
      setAddEmailError("이미 요청을 보냈습니다");
      return;
    }

    // 이미 받은 요청이 있는지 확인
    const alreadyReceived = receivedRequests.some(
      (r) => r.requester?.email?.toLowerCase() === addEmail.toLowerCase(),
    );
    if (alreadyReceived) {
      setAddEmailError("받은 요청을 확인해주세요");
      return;
    }

    setAddEmailError("");
    setLoadingAdd(true);
    try {
      await requestFriend(addEmail);
      setAddEmail("");
      await refreshSent();
    } catch (e) {
      console.error(e);
      // 서버 에러 메시지를 사용자 친화적으로 매핑
      const msg = String(e?.message || "").toLowerCase();
      const isNotFound =
        msg.includes("존재") ||
        msg.includes("없") ||
        (msg.includes("not") && msg.includes("found"));
      if (isNotFound) setAddEmailError("존재하지 않는 이메일입니다");
      else setAddEmailError(e?.message || "존재하지 않는 이메일입니다");
    } finally {
      setLoadingAdd(false);
    }
  };

  useEffect(() => {
    // 초기 로드
    (async () => {
      await Promise.all([refreshFriends(), refreshReceived(), refreshSent()]);
    })();
  }, [flattenFriend, setFriends, cacheProfile, addFriendStore, meId]);

  useEffect(() => {
    setFriendsLocal(storeFriends);
  }, [storeFriends]);

  // 내 프로필 정보 API로 가져오기 (/query/users/{user_id})
  useEffect(() => {
    if (meId) {
      const loadMyProfile = async () => {
        try {
          const profile = await userApi.getUser(meId);
          setMyProfile(profile);
        } catch (e) {
          console.error("내 프로필 로드 실패:", e);
        }
      };
      loadMyProfile();
    }
  }, [meId]);

  const [, setLoadingProfile] = useState(false);
  const [query, setQuery] = useState("");
  const [detailUser, setDetailUser] = useState(null); // {user, isSelf}
  const [loadingAdd, setLoadingAdd] = useState(false);
  const [loadingReceived, setLoadingReceived] = useState(false);
  const [loadingSent, setLoadingSent] = useState(false);

  const filtered = useMemo(() => {
    const base = Array.isArray(friends)
      ? friends.filter((f) => !f?.is_deleted)
      : [];
    if (!query) return base;
    const q = query.toLowerCase();
    return base.filter(
      (f) =>
        f.name.toLowerCase().includes(q) || f.email.toLowerCase().includes(q),
    );
  }, [friends, query]);

  const openFriendDetail = async (user) => {
    // 원본 리스트 아이템에 담겨온 친구관계 id 보존
    const relationId =
      (user &&
        (user.friend_id ??
          (user.id && user.user_id !== user.id ? user.id : undefined))) ||
      undefined;
    const id = user?.user_id ?? user?.id;
    if (!id) {
      const payload = relationId ? { ...user, friend_id: relationId } : user;
      setDetailUser({ user: payload, isSelf: false });
      return;
    }
    setLoadingProfile(true);
    try {
      const fresh = await userApi.getUser(id);
      // preserve friend relation id if present
      const merged = relationId ? { ...fresh, friend_id: relationId } : fresh;
      const isSelf = Number(id) === Number(meId);
      setDetailUser({ user: merged, isSelf });
    } catch (e) {
      console.error(e);
      window.alert(e?.message || "사용자 정보 조회 실패");
    } finally {
      setLoadingProfile(false);
    }
  };

  const handleStartDM = async (user) => {
    try {
      const friendId = user?.user_id || user?.id;
      if (!friendId || !meId) {
        window.alert("사용자 정보를 찾을 수 없어요.");
        return;
      }
      const result = await ensureDirectChat(meId, friendId);
      if (result?.project_id) {
        // 1:1 채팅방 제목을 상대방 이름으로 설정
        const friendName = user?.nickname || user?.name || `친구 #${friendId}`;

        // 기존 채팅방이 있는지 확인하고 이름 업데이트
        const existingChat = chats.find((c) => c.id === result.project_id);
        if (existingChat) {
          // 기존 채팅방 이름 업데이트
          updateChatName(result.project_id, friendName);
        } else {
          // 새 채팅방 생성
          const dmChat = ensureDMChat(friendName, result.project_id);
        }

        // 참여자 정보 설정 (나와 상대방)
        const me = useUserStore.getState().me;
        const myName = me?.nickname || me?.name || "알 수 없음";
        const participants = [
          { user_id: meId, name: myName, nickname: myName, isMe: true },
          {
            user_id: friendId,
            name: friendName,
            nickname: friendName,
            isOwner: false,
          },
        ];
        setChatParticipants(result.project_id, participants);

        navigate(`/chat/${result.project_id}`, { state: { title: friendName } });
        setDetailUser(null); // 모달 닫기
      } else {
        window.alert("1:1 채팅방 생성에 실패했어요.");
      }
    } catch (e) {
      console.error(e);
      window.alert(e?.message || "1:1 채팅방 생성 실패");
    }
  };

  return (
    <div className="friend-page">
      <div className="friend-page__header">
        <h2 className="friend-page__title">친구</h2>
      </div>

      <div className="friend-page__grid">
        <div className="friend-page__col friend-page__col--left">
          <div className="friend-page__me" role="region" aria-label="내 프로필">
            <div className="friend-page__me__avatar">
              <ProfileImage
                name={myProfile?.nickname || myProfile?.name}
                src={myProfile?.profile_image}
                size={96}
              />
              <button
                className="friend-page__me__edit"
                aria-label="프로필 수정"
                onClick={() => setDetailUser({ user: myProfile, isSelf: true })}
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M12 20h9M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
                </svg>
              </button>
            </div>
            <div className="friend-page__me__nickname">
              {myProfile?.nickname || myProfile?.name || "나"}
            </div>
          </div>

          <hr color="#e5e7eb" />

          <div className="friend-page__my-friends">
            <ListSearchBar value={query} onChange={setQuery} />
            <FriendList items={filtered} onClickItem={openFriendDetail} />
          </div>
        </div>

        <div className="friend-page__col friend-page__col--right">
          <div className="friend-page__add">
            <div className="friend-page__add-title">친구 추가</div>
            <div className="friend-page__add-form">
              <div style={{ position: "relative", flex: 1, minWidth: 0 }}>
                <input
                className="friend-page__add-input"
                type="email"
                placeholder="이메일로 친구를 검색해보세요"
                value={addEmail}
                style={{ width: "100%" }}
                onChange={(e) => {
                  const v = e.target.value;
                  setAddEmail(v);
                  if (addEmailError) setAddEmailError("");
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
                    const at = addEmail.indexOf("@");
                    const local = at >= 0 ? addEmail.slice(0, at) : addEmail;
                    if (domainActive >= 0 && local) {
                      e.preventDefault();
                      const domain = domainItems[domainActive];
                      setAddEmail(local + domain);
                      setShowDomainList(false);
                    } else if (!addEmail.includes("@") && domainItems.length > 0 && local) {
                      e.preventDefault();
                      setAddEmail(local + domainItems[0]);
                      setShowDomainList(false);
                    }
                  } else if (e.key === "Escape") {
                    setShowDomainList(false);
                  }
                }}
                onBlur={() => {
                  setTimeout(() => setShowDomainList(false), 100);
                }}
                onFocus={() => {
                  const v = addEmail;
                  const at = v.indexOf("@");
                  const local = at >= 0 ? v.slice(0, at) : v;
                  const typed = at >= 0 ? v.slice(at) : "";
                  if (local) {
                    const items = DOMAIN_OPTIONS.filter((d) => (typed ? d.startsWith(typed.toLowerCase()) : true));
                    setDomainItems(items);
                    setShowDomainList(items.length > 0);
                  }
                }}
                onKeyPress={(e) => e.key === "Enter" && handleAddFriend()}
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
                      const at = addEmail.indexOf("@");
                      const local = at >= 0 ? addEmail.slice(0, at) : addEmail;
                      return (
                        <li
                          key={d}
                          onMouseDown={(e) => e.preventDefault()}
                          onClick={() => {
                            if (!local) return;
                            setAddEmail(local + d);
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
              <button
                className="friend-page__add-btn"
                onClick={handleAddFriend}
                disabled={loadingAdd}
              >
                {loadingAdd ? "요청 중..." : "요청"}
              </button>
            </div>
            {addEmailError && (
              <div className="friend-page__add-error">{addEmailError}</div>
            )}
          </div>

          <div className="friend-page__requests">
            <div className="friend-page__requests-header">
              <h3>
                받은 요청{" "}
                <span className="friend-page__badge">
                  {receivedRequests?.length || 0}
                </span>
              </h3>
              <button
                className="friend-page__refresh"
                onClick={refreshReceived}
                disabled={loadingReceived}
                aria-label="받은 요청 새로고침"
              >
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <polyline points="23 4 23 10 17 10"></polyline>
                  <polyline points="1 20 1 14 7 14"></polyline>
                  <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"></path>
                  <path d="M20.49 15a9 9 0 0 1-14.85 3.36L1 14"></path>
                </svg>
              </button>
            </div>
            {loadingReceived ? (
              <div className="friend-page__loading">불러오는 중...</div>
            ) : receivedRequests.length > 0 ? (
              <ul className="friend-page__request-list">
                {receivedRequests.map((r) => {
                  const user = r?.requester;
                  return (
                    <li key={r.friend_id} className="friend-page__request-item">
                      <div className="friend-page__request-info">
                        <ProfileImage
                          name={user?.nickname || user?.name}
                          src={user?.profile_image}
                          size={35}
                        />
                        <div>
                          <div className="friend-page__request-name">
                            {user?.nickname || user?.name}
                          </div>
                          <div className="friend-page__request-email">
                            {user?.email}
                          </div>
                        </div>
                      </div>
                      <div className="friend-page__request-actions">
                        <button
                          className="icon-btn icon-btn--accept"
                          aria-label="수락"
                          onClick={() => handleAccept(r.friend_id)}
                        >
                          ✓
                        </button>
                        <button
                          className="icon-btn icon-btn--reject"
                          aria-label="거절"
                          onClick={() => handleReject(r.friend_id)}
                        >
                          ✕
                        </button>
                      </div>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <div className="friend-page__empty">받은 친구 요청이 없어요.</div>
            )}
          </div>

          <div className="friend-page__requests">
            <div className="friend-page__requests-header">
              <h3>
                보낸 요청
                <span className="friend-page__badge">
                  {sentRequests?.length || 0}
                </span>
              </h3>
              <button
                className="friend-page__refresh"
                onClick={refreshSent}
                disabled={loadingSent}
                aria-label="보낸 요청 새로고침"
              >
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <polyline points="23 4 23 10 17 10"></polyline>
                  <polyline points="1 20 1 14 7 14"></polyline>
                  <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"></path>
                  <path d="M20.49 15a9 9 0 0 1-14.85 3.36L1 14"></path>
                </svg>
              </button>
            </div>
            {loadingSent ? (
              <div className="friend-page__loading">불러오는 중...</div>
            ) : sentRequests.length > 0 ? (
              <div className="sent-chips">
                {sentRequests.map((r) => {
                  const user = r?.receiver;
                  const label = user?.email || user?.nickname || user?.name;
                  return (
                    <span key={r.friend_id} className="chip">
                      <span className="chip__label">{label}</span>
                      <button
                        className="chip__close"
                        aria-label="요청 취소"
                        onClick={() => handleCancel(r.friend_id)}
                      >
                        ✕
                      </button>
                    </span>
                  );
                })}
              </div>
            ) : (
              <div className="friend-page__empty">보낸 친구 요청이 없어요.</div>
            )}
          </div>
        </div>
      </div>

      {detailUser && (
        <ProfileDetailModal
          user={detailUser.user}
          isSelf={detailUser.isSelf}
          onClose={() => setDetailUser(null)}
          onStartDM={handleStartDM}
          onSaveSelf={async ({
            nickname,
            email,
            language,
            profile_image,
            profileImageFile,
          }) => {
            try {
              await updateCurrentUser({
                nickname,
                email,
                language,
                profile_image,
                profileImageFile,
              });
              const refreshed = await userApi.getCurrentUser();
              // 스토어 및 로컬 상태 동기화
              if (refreshed) {
                setMeFull(refreshed);
                setAuthUser(refreshed);
                setMyProfile(refreshed);
              }
              window.alert("프로필이 저장되었어요.");
              setDetailUser(null);
            } catch (e) {
              console.error(e);
              window.alert(e?.message || "프로필 저장 실패");
            }
          }}
          onDeleteFriend={async (friend_id) => {
            if (!friend_id) {
              window.alert("삭제할 친구 정보를 찾을 수 없어요.");
              return;
            }
            try {
              await apiDeleteFriend(friend_id);
              await refreshFriends();
              window.alert("친구를 삭제했어요.");
              setDetailUser(null);
            } catch (e) {
              console.error(e);
              window.alert(e?.message || "친구 삭제 실패");
            }
          }}
        />
      )}
    </div>
  );
};

export default FriendPage;
