// 친구페이지 & 마이페이지
import { useMemo, useState, useEffect, useCallback } from 'react';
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
import { userApi } from '../../apis/totalGetApi.js';
import { deleteCurrentUser, logout as apiLogout } from '../../apis/authApi.js';
import { useAuthStore } from '../../store/auth';
import { getFriendList, requestFriend, deleteFriend as apiDeleteFriend } from '../../apis/friendApi';
import { getUserInfo, updateUserInfo } from '../../apis/chatApi.js';

const FriendPage = () => {
   const navigate = useNavigate();
   const ensureDMChat = useChatStore(s => s.ensureDMChat);
   const setChatParticipants = useChatStore(s => s.setChatParticipants);
   // 내 프로필: 전역 userStore에서 user_id만 가져옴
   const meId = useUserStore(s => s.me?.user_id);
   const setMeFull = useUserStore(s => s.setMeFull);
   const setAuthUser = useAuthStore(s => s.setUser);
   const clientLogout = useAuthStore(s => s.logout);
   const cacheProfile = useUserStore(s => s.cacheProfile);
   const addFriendStore = useUserStore(s => s.addFriend);
   const storeFriends = useUserStore(s => s.friends);
   const setFriends = useUserStore(s => s.setFriends);
   const removeFriendStore = useUserStore(s => s.removeFriend);

   const [friends, setFriendsLocal] = useState(storeFriends);
   const [myProfile, setMyProfile] = useState(null);

   // friends API 응답을 평탄화하여 사용자 객체에 friend_id를 주입
   const flattenFriend = useCallback((item) => {
      if (!item) return null;
      // 이미 평탄화된 형태
      if ((item.user_id ?? item.id) && item.friend_id != null) return item;
      const fid = item.friend_id ?? item.id; // relation id 후보
      let userObj = null;
      // 일반 케이스: user / friend / profile / user_info 등의 필드에 사용자 객체가 올 수 있음
      userObj = item.user || item.friend || item.profile || item.user_info || null;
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
      if (!userObj && (item.user_id || item.email || item.name || item.nickname)) {
         userObj = {
            user_id: item.user_id ?? item.id,
            email: item.email,
            name: item.name,
            nickname: item.nickname ?? item.name,
            profile_image: item.profile_image ?? item.avatarUrl,
         };
      }
      return userObj ? { ...userObj, friend_id: fid } : null;
   }, [meId]);

   // 친구 목록 새로고침 함수 (알림 수락/거절 후 재사용)
   const refreshFriends = async () => {
      try {
         const res = await getFriendList();
         const raw = Array.isArray(res?.friends) ? res.friends : [];
         const list = raw.map(flattenFriend).filter(Boolean);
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
            const raw = Array.isArray(res?.friends) ? res.friends : [];
            const list = raw.map(flattenFriend).filter(Boolean);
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
   }, [flattenFriend, setFriends, cacheProfile, addFriendStore]);

   useEffect(() => {
      setFriendsLocal(storeFriends);
   }, [storeFriends]);

   // 내 프로필 정보 API로 가져오기
   useEffect(() => {
      if (meId) {
         const loadMyProfile = async () => {
            try {
               const profile = await getUserInfo(meId);
               setMyProfile(profile);
            } catch (e) {
               console.error('내 프로필 로드 실패:', e);
            }
         };
         loadMyProfile();
      }
   }, [meId]);

   const [, setLoadingProfile] = useState(false);
   const [, setAdding] = useState(false);

   const [query, setQuery] = useState('');
   const [addOpen, setAddOpen] = useState(false);
   const [detailUser, setDetailUser] = useState(null); // {user, isSelf}

   const filtered = useMemo(() => {
      const base = Array.isArray(friends) ? friends.filter(f => !f?.is_deleted) : [];
      if (!query) return base;
      const q = query.toLowerCase();
      return base.filter(f => f.name.toLowerCase().includes(q) || f.email.toLowerCase().includes(q));
   }, [friends, query]);

   const openFriendDetail = async (user) => {
      // 원본 리스트 아이템에 담겨온 친구관계 id 보존
      const relationId = (user && (
         user.friend_id ?? (user.id && user.user_id !== user.id ? user.id : undefined)
      )) || undefined;
      const id = user?.user_id ?? user?.id;
      if (!id) {
         const payload = relationId ? { ...user, friend_id: relationId } : user;
         setDetailUser({ user: payload, isSelf: false });
         return;
      }
      setLoadingProfile(true);
      try {
         const fresh = await userApi.getUserById(id);
         // preserve friend relation id if present
         const merged = relationId ? { ...fresh, friend_id: relationId } : fresh;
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

         {/* 내 프로필 (센터 정렬 + 큰 이미지 + 펜 아이콘) */}
        <div className="friend-page__me" role="region" aria-label="내 프로필">
           <div className="friend-page__me__avatar">
             <ProfileImage name={myProfile?.nickname || myProfile?.name} src={myProfile?.profile_image} size={96} />
             <button
               className="friend-page__me__edit"
               aria-label="프로필 수정"
               onClick={() => setDetailUser({ user: myProfile, isSelf: true })}
             >
               <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                 <path d="M12 20h9M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
               </svg>
             </button>
           </div>
           <div className="friend-page__me__nickname">{myProfile?.nickname || myProfile?.name || '나'}</div>
        </div>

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
               onSaveSelf={async ({ nickname, email, profile_image }) => {
                  // 서버에 프로필 저장 후, 응답으로 전역 스토어 갱신
                  try {
                     const updated = await updateUserInfo(meId, { nickname, email, profile_image });
                     // 전역 스토어 동기화
                     setMeFull(updated);
                     setAuthUser(updated);
                     // 로컬 프로필 상태도 갱신
                     setMyProfile(updated);
                     // 프로필 캐시 최신화 (채팅/리스트에서 최신 닉네임 사용)
                     try { cacheProfile?.(updated); } catch (e) {
                       console.warn('프로필 캐시 업데이트 실패:', e);
                     }
                     // 친구 목록도 최신화 (친구목록 카드에서 표시되는 이름/이미지 갱신)
                     try { await refreshFriends(); } catch (e) {
                       console.warn('친구 목록 새로고침 실패:', e);
                     }
                     setDetailUser(null);
                  } catch (e) {
                     console.error(e);
                     window.alert(e?.message || '프로필 저장 실패');
                  }
               }}
               onDeleteSelf={async () => {
                  const ok = window.confirm('정말 탈퇴하시겠습니까? 이 작업은 되돌릴 수 없습니다.');
                  if (!ok) return;
                  try {
                     await deleteCurrentUser();
                     try { await apiLogout(); } catch (e) {
                    console.warn('로그아웃 API 실패:', e);
                  }
                  } catch (e) {
                     console.error(e);
                     window.alert(e?.message || '회원 탈퇴 실패');
                     return;
                  } finally {
                     try { clientLogout(); } catch (e) {
                    console.warn('클라이언트 로그아웃 실패:', e);
                  }
                     setDetailUser(null);
                  }
                  navigate('/login', { replace: true });
               }}
               onDeleteFriend={async user_id => {
                  // 전달값은 user_id 기준. 서버도 user_id로 삭제를 받는다고 가정하고 직접 호출
                  const targetUserId = Number(user_id ?? detailUser?.user?.user_id ?? detailUser?.user?.id);
                  if (!Number.isFinite(targetUserId)) {
                     window.alert('삭제할 사용자를 찾을 수 없습니다.');
                     return;
                  }
                  const ok = window.confirm('친구를 삭제하시겠어요?');
                  if (!ok) return;
                  // 낙관적 업데이트: 내 목록에서 우선 제거
                  try {
                     removeFriendStore?.(targetUserId);
                     setFriendsLocal(prev => prev.filter(f => (f.user_id ?? f.id) !== targetUserId));
                  } catch (e) {
                    console.warn('낙관적 업데이트 실패:', e);
                  }
                  // 서버 요청
                  try {
                     // 1차: user_id로 삭제 시도 (백엔드가 user_id를 허용하는 경우)
                     await apiDeleteFriend(targetUserId);
                     // 서버 기준 최신 목록으로 동기화 (양측 제거 보장)
                     await refreshFriends();
                  } catch (e1) {
                     // 2차: 최신 목록을 받아 relation(friend_id) 해석 후 재시도
                     try {
                        const res = await getFriendList();
                        const list = Array.isArray(res?.friends) ? res.friends : [];
                        const entry = list.find(f => Number(f.user_id ?? f.id) === targetUserId);
                        const fid = entry?.friend_id ?? (entry && entry.id && entry.id !== entry.user_id ? entry.id : undefined);
                        if (fid) {
                           await apiDeleteFriend(fid);
                           await refreshFriends();
                        } else {
                           throw e1;
                        }
                     } catch (e2) {
                        console.error(e2);
                        window.alert(e2?.message || '친구 삭제 실패');
                     }
                  } finally {
                     setDetailUser(null);
                  }
               }}
               onStartDM={friend => {
                  if (!friend) return;
                  // 전역 스토어에 1:1(DM) 채팅 생성/보장 후 즉시 이동
                  const myId = Number(meId);
                  const friendId = Number(friend?.user_id ?? friend?.id);
                  if (!Number.isFinite(myId) || !Number.isFinite(friendId)) return;
                  const dmId = `direct_${myId}_${friendId}`;

                  const mePart = myProfile
                     ? {
                          user_id: myId,
                          id: myId,
                          name: myProfile.name,
                          nickname: myProfile.nickname,
                          profile_image: myProfile.profile_image,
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
