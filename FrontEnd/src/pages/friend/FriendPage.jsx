// 친구페이지 & 마이페이지
import { useMemo, useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import ProfileImage from '../../components/ProfileImage';
import ListSearchBar from './ListSearchBar';
import FriendList from './FriendList';
import AddFriendModal from './AddFriendModal';
import FriendAlarm from './FriendAlarm';
import ProfileDetailModal from './ProfileDetailModal';
import './FriendPage.css';
import { getUserById, updateCurrentUser } from '../../apis/authApi';
import { useAuthStore } from '../../store/auth';
import { getFriendList, requestFriend, deleteFriend as apiDeleteFriend } from '../../apis/friendApi';

const FriendPage = () => {
   const navigate = useNavigate();
   const ensureDMChat = useChatStore(s => s.ensureDMChat);
   const setChatParticipants = useChatStore(s => s.setChatParticipants);
   // 내 프로필: 전역 userStore 사용
   const me = useUserStore(s => s.me);
   const setMeFull = useUserStore(s => s.setMeFull);
   const setAuthUser = useAuthStore(s => s.setUser);
   const cacheProfile = useUserStore(s => s.cacheProfile);
   const addFriendStore = useUserStore(s => s.addFriend);
   const storeFriends = useUserStore(s => s.friends);
   const setFriends = useUserStore(s => s.setFriends);
   const removeFriendStore = useUserStore(s => s.removeFriend);

   const [friends, setFriendsLocal] = useState(storeFriends);

   // 친구 목록 새로고침 함수 (알림 수락/거절 후 재사용)
   const refreshFriends = async () => {
      try {
         const res = await getFriendList();
         const list = Array.isArray(res?.friends) ? res.friends : [];
         setFriends(list);
         setFriendsLocal(list);
         list.forEach(f => {
            cacheProfile?.(f);
            addFriendStore?.(f);
         });
      } catch (e) {
         console.error(e);
      }
   };

   useEffect(() => {
      // 초기 로드: 백엔드에서 친구 목록 불러오기
      const load = async () => {
         try {
            const res = await getFriendList();
            const list = Array.isArray(res?.friends) ? res.friends : [];
            setFriends(list);
            setFriendsLocal(list);
            list.forEach(f => {
               cacheProfile?.(f);
               addFriendStore?.(f);
            });
         } catch (e) {
            console.error(e);
         }
      };
      load();
   }, [setFriends, cacheProfile, addFriendStore]);

   useEffect(() => {
      setFriendsLocal(storeFriends);
   }, [storeFriends]);

   const [, setLoadingProfile] = useState(false);
   const [, setAdding] = useState(false);

   const [query, setQuery] = useState('');
   const [addOpen, setAddOpen] = useState(false);
   const [detailUser, setDetailUser] = useState(null); // {user, isSelf}

   const filtered = useMemo(() => {
      if (!query) return friends;
      const q = query.toLowerCase();
      return friends.filter(f => f.name.toLowerCase().includes(q) || f.email.toLowerCase().includes(q));
   }, [friends, query]);

   const openFriendDetail = async (user) => {
      const id = user?.user_id ?? user?.id;
      if (!id) {
         setDetailUser({ user, isSelf: false });
         return;
      }
      setLoadingProfile(true);
      try {
         const fresh = await getUserById(id);
         // preserve friend relation id if present
         const merged = user?.friend_id ? { ...fresh, friend_id: user.friend_id } : fresh;
         setDetailUser({ user: merged, isSelf: false });
      } catch (e) {
         console.error(e);
         window.alert(e?.message || '사용자 정보 조회 실패');
      } finally {
         setLoadingProfile(false);
      }
   };

   return (
      <div className="friend-page">
         <div className="friend-page__header">
            <h2 className="friend-page__title">친구</h2>
            <button className="friend-page__add-btn" onClick={() => setAddOpen(true)} title="친구 추가">
               ＋
            </button>
         </div>

         {/* 친구 요청 알림함 */}
         <FriendAlarm onChanged={refreshFriends} />

         {/* 내 프로필 */}
         <button className="friend-page__me" onClick={() => setDetailUser({ user: me, isSelf: true })}>
            <ProfileImage name={me?.nickname || me?.name} src={me?.profile_image} size={36} />
            <span className="friend-page__me__name">{me?.nickname || me?.name || '나'}</span>
         </button>

         <hr />

         {/* 검색바 */}
         <ListSearchBar value={query} onChange={setQuery} />

         {/* 친구 리스트 */}
         <FriendList items={filtered} onClickItem={openFriendDetail} />

         {addOpen && (
            <AddFriendModal
               onClose={() => setAddOpen(false)}
               onAdd={({ email }) => {
                  if (!email) return;
                  setAdding(true);
                  (async () => {
                     try {
                        await requestFriend(email);
                        window.alert('친구 요청을 보냈습니다');
                     } catch (e) {
                        console.error(e);
                        window.alert(e?.message || '친구 요청 실패');
                     } finally {
                        setAdding(false);
                        setAddOpen(false);
                     }
                  })();
               }}
            />
         )}
         {detailUser && (
            <ProfileDetailModal
               user={detailUser.user}
               isSelf={detailUser.isSelf}
               onClose={() => setDetailUser(null)}
               onSaveSelf={async ({ nickname, profile_image }) => {
                  // 서버에 프로필 저장 후, 응답으로 전역 스토어 갱신
                  try {
                     const updated = await updateCurrentUser({ nickname, profile_image });
                     // 전역 스토어 동기화
                     setMeFull(updated);
                     setAuthUser(updated);
                     // 프로필 캐시 최신화 (채팅/리스트에서 최신 닉네임 사용)
                     try { cacheProfile?.(updated); } catch {}
                     // 친구 목록도 최신화 (친구목록 카드에서 표시되는 이름/이미지 갱신)
                     try { await refreshFriends(); } catch {}
                     setDetailUser(null);
                  } catch (e) {
                     console.error(e);
                     window.alert(e?.message || '프로필 저장 실패');
                  }
               }}
               onDeleteFriend={async friend_id => {
                  // friend_id가 없으면 현재 친구 목록에서 선택한 유저의 relation id를 찾아서 보완
                  let fid = friend_id;
                  if (!fid) {
                     try {
                        const targetUserId = Number(detailUser?.user?.user_id ?? detailUser?.user?.id);
                        if (Number.isFinite(targetUserId)) {
                           const entry = (friends || []).find(f => Number(f.user_id ?? f.id) === targetUserId);
                           fid = entry?.friend_id;
                        }
                     } catch {}
                  }
                  if (!fid) {
                     window.alert('친구 식별값을 찾을 수 없습니다. 목록을 새로고침한 뒤 다시 시도하세요.');
                     return;
                  }
                  const ok = window.confirm('친구를 삭제하시겠어요?');
                  if (!ok) return;
                  // 낙관적 업데이트: 내 목록에서 우선 제거
                  try {
                     const targetUserId = Number(detailUser?.user?.user_id ?? detailUser?.user?.id);
                     if (Number.isFinite(targetUserId)) {
                        removeFriendStore?.(targetUserId);
                        setFriendsLocal(prev => prev.filter(f => (f.user_id ?? f.id) !== targetUserId));
                     }
                  } catch {}
                  // 서버 요청
                  try {
                     await apiDeleteFriend(fid);
                     // 서버 기준 최신 목록으로 동기화 (양측 제거 보장)
                     await refreshFriends();
                  } catch (e) {
                     console.error(e);
                     window.alert(e?.message || '친구 삭제 실패');
                  } finally {
                     setDetailUser(null);
                  }
               }}
               onStartDM={friend => {
                  if (!friend) return;
                  // 전역 스토어에 1:1(DM) 채팅 생성/보장 후 즉시 이동
                  const myId = Number(me?.user_id);
                  const friendId = Number(friend?.user_id ?? friend?.id);
                  if (!Number.isFinite(myId) || !Number.isFinite(friendId)) return;
                  const dmId = `direct_${myId}_${friendId}`;

                  const mePart = me
                     ? {
                          user_id: myId,
                          id: myId,
                          name: me.name,
                          nickname: me.nickname,
                          profile_image: me.profile_image,
                       }
                     : null;
                  const otherPart = {
                     user_id: friendId,
                     id: friendId,
                     name: friend.name,
                     nickname: friend.nickname ?? friend.name,
                     profile_image: friend.profile_image ?? friend.avatarUrl ?? '',
                  };
                  const participants = [mePart, otherPart].filter(Boolean);
                  // 미리 DM 방을 스토어에 보장 생성 (id 고정)
                  ensureDMChat(friend.nickname || friend.name || 'DM', dmId, participants);
                  setChatParticipants?.(dmId, participants);
                  setDetailUser(null);
                  navigate(`/chat/${dmId}`, {
                     state: { title: friend.nickname || friend.name, counterpart: friend, type: 'dm' },
                  });
               }}
            />
         )}
      </div>
   );
};

export default FriendPage;
