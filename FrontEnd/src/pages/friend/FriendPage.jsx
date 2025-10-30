// 친구페이지 & 마이페이지
import { useMemo, useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import ProfileImage from '../../components/ProfileImage';
import ListSearchBar from './ListSearchBar';
import FriendList from './FriendList';
import AddFriendModal from './AddFriendModal';
import ProfileDetailModal from './ProfileDetailModal';
import './FriendPage.css';

const FriendPage = () => {
   const navigate = useNavigate();
   const ensureDMChat = useChatStore(s => s.ensureDMChat);
   const setChatParticipants = useChatStore(s => s.setChatParticipants);
   // 내 프로필: 전역 userStore 사용
   const me = useUserStore(s => s.me);
   const setMe = useUserStore(s => s.setMe);
   const cacheProfile = useUserStore(s => s.cacheProfile);
   const addFriendStore = useUserStore(s => s.addFriend);

   // 친구 목록 하드코딩
   const [friends, setFriends] = useState([
      { user_id: 2, name: '강민우', email: 'lee@example.com', profile_image: '/src/assets/kang.png' },
      { user_id: 3, name: '박유현', email: 'kim@example.com', profile_image: '/src/assets/park.png' },
      {
         user_id: 4,
         name: '박작가',
         email: 'park@example.com',
         profile_image: 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQQFy_4xu2FVU0ujcVLz-BMwCDn2CiQyy2kGg&s',
      },
      {
         user_id: 5,
         name: '사장님',
         email: 'boss@example.com',
         profile_image: 'https://ilovecharacter.com/news/data/20250501/p1065572674315832_650_thum.png',
      },
   ]);

   useEffect(() => {
      if (Array.isArray(friends)) {
         friends.forEach(f => {
            cacheProfile?.(f);
            addFriendStore?.(f);
         });
      }
   }, [friends, cacheProfile, addFriendStore]);

   const [query, setQuery] = useState('');
   const [addOpen, setAddOpen] = useState(false);
   const [detailUser, setDetailUser] = useState(null); // {user, isSelf}

   const filtered = useMemo(() => {
      if (!query) return friends;
      const q = query.toLowerCase();
      return friends.filter(f => f.name.toLowerCase().includes(q) || f.email.toLowerCase().includes(q));
   }, [friends, query]);

   return (
      <div className="friend-page">
         <div className="friend-page__header">
            <h2 className="friend-page__title">친구</h2>
            <button className="friend-page__add-btn" onClick={() => setAddOpen(true)} title="친구 추가">
               ＋
            </button>
         </div>

         {/* 내 프로필 */}
         <button className="friend-page__me" onClick={() => setDetailUser({ user: me, isSelf: true })}>
            <ProfileImage name={me?.nickname || me?.name} src={me?.profile_image} size={36} />
            <span className="friend-page__me__name">{me.nickname || me.name}</span>
         </button>

         <hr />

         {/* 검색바 */}
         <ListSearchBar value={query} onChange={setQuery} />

         {/* 친구 리스트 */}
         <FriendList items={filtered} onClickItem={user => setDetailUser({ user, isSelf: false })} />

         {addOpen && <AddFriendModal onClose={() => setAddOpen(false)} />}
         {detailUser && (
            <ProfileDetailModal
               user={detailUser.user}
               isSelf={detailUser.isSelf}
               onClose={() => setDetailUser(null)}
               onSaveSelf={data => {
                  // data: { name, profile_image } -> store 저장 및 로컬스토리지 반영
                  setMe(data);
                  setDetailUser(null);
               }}
               onDeleteFriend={user_id => {
                  if (!user_id) return;
                  const ok = window.confirm('친구를 삭제하시겠어요?');
                  if (!ok) return;
                  setFriends(prev => prev.filter(f => f.user_id !== user_id));
                  setDetailUser(null);
               }}
               onStartDM={friend => {
                  if (!friend) return;
                  // 전역 스토어에 1:1(DM) 채팅 생성/보장 후 즉시 이동
                  const mePart = me
                     ? {
                          user_id: me.user_id,
                          id: me.user_id,
                          name: me.name,
                          nickname: me.nickname,
                          profile_image: me.profile_image,
                       }
                     : null;
                  const otherPart = {
                     user_id: friend.user_id ?? friend.id,
                     id: friend.user_id ?? friend.id,
                     name: friend.name,
                     nickname: friend.nickname ?? friend.name,
                     profile_image: friend.profile_image ?? friend.avatarUrl ?? '',
                  };
                  const participants = [mePart, otherPart].filter(Boolean);
                  const chat = ensureDMChat(friend.name, undefined, participants);
                  setDetailUser(null);
                  if (chat?.id) {
                     // persist participants on the chat item for reliable rendering
                     setChatParticipants?.(chat.id, participants);
                     navigate(`/chat/${chat.id}`, { state: { title: friend.name, counterpart: friend, type: 'dm' } });
                  }
               }}
            />
         )}
      </div>
   );
};

export default FriendPage;
