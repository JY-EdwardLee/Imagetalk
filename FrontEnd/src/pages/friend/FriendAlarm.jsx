import { useEffect, useState, useCallback } from "react";
import {
  getFriendRequests,
  acceptFriend,
  rejectFriend,
} from "../../apis/friendApi";

// 친구요청 알림함: 보류중(PENDING) 요청 목록 표시 + 수락/거절
// props:
// - onChanged?: () => void  // 수락/거절 후 상위 목록 갱신 필요 시 호출
const FriendAlarm = ({ onChanged }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [requests, setRequests] = useState([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getFriendRequests();
      // API는 { requests: [...] } 형태라고 가정
      const list = Array.isArray(res?.requests)
        ? res.requests
        : Array.isArray(res)
          ? res
          : [];
      setRequests(list);
    } catch (e) {
      console.error(e);
      setError(e?.message || "친구 요청 목록 조회 실패");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleAccept = async (friend_id) => {
    if (friend_id === undefined || friend_id === null) return;
    try {
      await acceptFriend(friend_id);
      await load();
      onChanged && onChanged();
    } catch (e) {
      console.error(e);
      window.alert(e?.message || "친구 요청 수락 실패");
    }
  };

  const handleReject = async (friend_id) => {
    if (friend_id === undefined || friend_id === null) return;
    try {
      await rejectFriend(friend_id);
      await load();
      onChanged && onChanged();
    } catch (e) {
      console.error(e);
      window.alert(e?.message || "친구 요청 거절 실패");
    }
  };

  return (
    <div
      className="friend-alarm"
      style={{
        padding: 12,
        border: "0.0625rem solid #eee",
        borderRadius: 8,
        background: "#fafafa",
        marginBottom: 12,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 8,
        }}
      >
        <h3 style={{ margin: 0, fontSize: 16 }}>친구 요청</h3>
        <button onClick={load} style={{ fontSize: 12, padding: "0.25rem 0.5rem" }}>
          새로고침
        </button>
      </div>

      {loading && (
        <div style={{ fontSize: 13, color: "#666" }}>불러오는 중...</div>
      )}
      {!!error && <div style={{ fontSize: 13, color: "#d00" }}>{error}</div>}

      {!loading &&
        !error &&
        (requests.length > 0 ? (
          <ul
            style={{
              listStyle: "none",
              margin: 0,
              padding: 0,
              display: "flex",
              flexDirection: "column",
              gap: 8,
            }}
          >
            {requests.map((r) => {
              const displayAvatar =
                r?.requester_profile_image ||
                r?.sender_profile_image ||
                r?.profile_image ||
                "";
              const displayName =
                r?.requester_nickname ||
                r?.requester_name ||
                r?.sender_nickname ||
                r?.sender_name ||
                r?.nickname ||
                r?.name ||
                r?.requester_email ||
                r?.email ||
                "알 수 없음";
              const displayInitial = (displayName || "U")[0];
              const relationId = r?.friend_id ?? r?.id;
              return (
                <li
                  key={relationId}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    padding: "0.5rem 0.625rem",
                    background: "#fff",
                    border: "0.0625rem solid #eee",
                    borderRadius: 6,
                  }}
                >
                  <div
                    style={{ display: "flex", alignItems: "center", gap: 10 }}
                  >
                    <div
                      style={{
                        width: 28,
                        height: 28,
                        borderRadius: "50%",
                        overflow: "hidden",
                        background: "#ddd",
                      }}
                    >
                      {displayAvatar ? (
                        <img
                          src={displayAvatar}
                          alt={displayName || "avatar"}
                          style={{
                            width: "100%",
                            height: "100%",
                            objectFit: "cover",
                          }}
                        />
                      ) : (
                        <div
                          style={{
                            width: "100%",
                            height: "100%",
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            color: "#666",
                            fontSize: 12,
                          }}
                        >
                          {displayInitial}
                        </div>
                      )}
                    </div>
                    <div style={{ display: "flex", flexDirection: "column" }}>
                      <span style={{ fontWeight: 600, fontSize: 14 }}>
                        {displayName}
                      </span>
                      {r?.created_at && (
                        <span style={{ fontSize: 11, color: "#888" }}>
                          {new Date(r.created_at).toLocaleString()}
                        </span>
                      )}
                    </div>
                  </div>
                  <div
                    style={{ display: "flex", alignItems: "center", gap: 6 }}
                  >
                    <button
                      onClick={() => handleAccept(relationId)}
                      style={{
                        padding: "0.375rem 0.625rem",
                        fontSize: 12,
                        background: "#2d8f2d",
                        color: "#fff",
                        border: 0,
                        borderRadius: 4,
                      }}
                    >
                      수락
                    </button>
                    <button
                      onClick={() => handleReject(relationId)}
                      style={{
                        padding: "0.375rem 0.625rem",
                        fontSize: 12,
                        background: "#d33",
                        color: "#fff",
                        border: 0,
                        borderRadius: 4,
                      }}
                    >
                      거절
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        ) : (
          <div style={{ fontSize: 13, color: "#666" }}>
            대기 중인 친구 요청이 없습니다.
          </div>
        ))}
    </div>
  );
};

export default FriendAlarm;
