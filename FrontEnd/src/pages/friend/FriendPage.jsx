// 친구페이지 & 마이페이지
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import { useUserStore } from "../../store/userStore";
import ProfileImage from "../../components/ProfileImage";
import ListSearchBar from "./ListSearchBar";
import FriendList from "./FriendList";
import AddFriendModal from "./AddFriendModal";
import ProfileDetailModal from "./ProfileDetailModal";
import "./FriendPage.css";

const FriendPage = () => {
  const navigate = useNavigate();
  const ensureDMChat = useChatStore((s) => s.ensureDMChat);
  // 내 프로필: 전역 userStore 사용
  const me = useUserStore((s) => s.me);
  const setMe = useUserStore((s) => s.setMe);

  // 친구 목록 하드코딩
  const [friends, setFriends] = useState([
    { user_id: 1, name: "이작가", email: "lee@example.com", profile_image: "" },
    { user_id: 2, name: "김작가", email: "kim@example.com", profile_image: "" },
    { user_id: 3, name: "박작가", email: "park@example.com", profile_image: "" },
    { user_id: 4, name: "사장님", email: "boss@example.com", profile_image: "" },
  ]);

  const [query, setQuery] = useState("");
  const [addOpen, setAddOpen] = useState(false);
  const [detailUser, setDetailUser] = useState(null); // {user, isSelf}

  const filtered = useMemo(() => {
    if (!query) return friends;
    const q = query.toLowerCase();
    return friends.filter(
      (f) =>
        f.name.toLowerCase().includes(q) || f.email.toLowerCase().includes(q),
    );
  }, [friends, query]);

  return (
    <div className="friend-page">
      <div className="friend-page__header">
        <h2 className="friend-page__title">친구</h2>
        <button
          className="friend-page__add-btn"
          onClick={() => setAddOpen(true)}
          title="친구 추가"
        >
          ＋
        </button>
      </div>

      {/* 내 프로필 */}
      <button
        className="friend-page__me"
        onClick={() => setDetailUser({ user: me, isSelf: true })}
      >
        <ProfileImage
          name={me?.nickname || me?.name}
          src={me?.profile_image}
          size={36}
        />
        <span className="friend-page__me__name">{me.nickname || me.name}</span>
      </button>

      <hr />

      {/* 검색바 */}
      <ListSearchBar value={query} onChange={setQuery} />

      {/* 친구 리스트 */}
      <FriendList
        items={filtered}
        onClickItem={(user) => setDetailUser({ user, isSelf: false })}
      />

      {addOpen && <AddFriendModal onClose={() => setAddOpen(false)} />}
      {detailUser && (
        <ProfileDetailModal
          user={detailUser.user}
          isSelf={detailUser.isSelf}
          onClose={() => setDetailUser(null)}
          onSaveSelf={(data) => {
            // data: { name, profile_image } -> store 저장 및 로컬스토리지 반영
            setMe(data);
            setDetailUser(null);
          }}
          onDeleteFriend={(user_id) => {
            if (!user_id) return;
            const ok = window.confirm("친구를 삭제하시겠어요?");
            if (!ok) return;
            setFriends((prev) => prev.filter((f) => f.user_id !== user_id));
            setDetailUser(null);
          }}
          onStartDM={(friend) => {
            if (!friend) return;
            // 전역 스토어에 1:1(DM) 채팅 생성/보장 후 즉시 이동
            const chat = ensureDMChat(friend.name);
            setDetailUser(null);
            if (chat?.id) {
              navigate(`/chat/${chat.id}`, { state: { title: friend.name } });
            }
          }}
        />
      )}
    </div>
  );
};

export default FriendPage;
