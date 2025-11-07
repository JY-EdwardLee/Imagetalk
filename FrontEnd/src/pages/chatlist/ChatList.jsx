// 각각 채팅
import { Link } from 'react-router-dom';
import ProjectImage from './ProjectImage';
import { useUserStore } from '../../store/userStore';
import { useChatStore } from '../../store/chatStore';
import './ChatList.css';

const ChatList = ({ items = [] }) => {
   const myUserId = useUserStore(s => s.me?.user_id);
   const profiles = useUserStore(s => s.profiles);
   const friends = useUserStore(s => s.friends);
   const messages = useChatStore(s => s.messages);

   const resolveUserById = uid => {
      if (uid == null) return null;
      return profiles?.[uid] || friends?.find?.(f => f.user_id === uid) || null;
   };
   const resolveUserByName = n => {
      if (!n) return null;
      const byFriend = friends?.find?.(f => f.nickname === n || f.name === n);
      if (byFriend) return byFriend;
      if (profiles) {
         for (const uid of Object.keys(profiles)) {
            const p = profiles[uid];
            if (p?.nickname === n || p?.name === n) return p;
         }
      }
      return null;
   };
   return (
      <div className="chat-list">
         {items.map(it => (
            <Link
               key={it.id}
               to={`/chat/${it.id}`}
               state={{ title: it.name, type: it.type, projectId: it.id }}
               className="chat-list__row"
               style={{ textDecoration: 'none', color: 'inherit' }}>
               {(() => {
                  // 1) 우선순위: 아이템에 이미 실린 participants 사용
                  let participants = Array.isArray(it.participants)
                     ? it.participants.map(p => ({
                          user_id: p.user_id ?? p.id,
                          id: p.user_id ?? p.id,
                          name: p.name,
                          nickname: p.nickname ?? p.name,
                          profile_image: p.profile_image ?? '',
                       }))
                     : [];
                  if (it.is_private) { // is_private가 true이면 DM
                     if (participants.length < 2) {
                        let mePart = null;
                        if (myUserId && !participants.some(p => p.user_id === myUserId)) {
                           const meProfile = resolveUserById(myUserId);
                           mePart = meProfile
                              ? {
                                   user_id: meProfile.user_id,
                                   id: meProfile.user_id,
                                   name: meProfile.name,
                                   nickname: meProfile.nickname,
                                   profile_image: meProfile.profile_image,
                                }
                              : null;
                           if (mePart) participants.push(mePart);
                        }
                        const other = resolveUserByName(it.name);
                        const otherPart = other
                           ? {
                                user_id: other.user_id ?? other.id,
                                id: other.user_id ?? other.id,
                                name: other.name,
                                nickname: other.nickname,
                                profile_image: other.profile_image,
                             }
                           : null;
                        participants = [mePart, otherPart].filter(Boolean);
                     }
                     if (participants.length < 2) {
                        const pid = String(it.id);
                        const list = messages?.[pid] || [];
                        const ids = [];
                        for (let i = list.length - 1; i >= 0 && ids.length < 2; i--) {
                           const sid = list[i]?.sender_id;
                           if (sid == null) continue;
                           if (!ids.includes(sid)) ids.push(sid);
                        }
                        participants = ids
                           .map(uid => {
                              const u = resolveUserById(uid);
                              return u
                                 ? {
                                      user_id: u.user_id ?? uid,
                                      id: u.user_id ?? uid,
                                      name: u.name,
                                      nickname: u.nickname,
                                      profile_image: u.profile_image,
                                   }
                                 : { user_id: uid, id: uid };
                           })
                           .filter(Boolean);
                     }
                  } else {
                     // project: only use chat item's participants; no fallback
                     participants = Array.isArray(it.participants)
                        ? it.participants.map(p => ({
                             user_id: p.user_id ?? p.id,
                             id: p.user_id ?? p.id,
                             name: p.name,
                             nickname: p.nickname ?? p.name,
                             profile_image: p.profile_image ?? '',
                          }))
                        : [];
                  }
                  return (
                     <ProjectImage
                        type={it.type}
                        name={it.name}
                        myUserId={myUserId}
                        participants={participants}
                        profile_images={it.profile_images || []}
                        unread={it.unread}
                     />
                  );
               })()}
               <div className="chat-list__spacer" />
               <div className="chat-list__text">
                  <div className="chat-list__title">{it.name}</div>
                  <div className="chat-list__last">{it.lastMessage || '대화 내용이 없습니다.'}</div>
               </div>
               <div className="chat-list__time">{it.lastTime ? it.lastTime : null}</div>
            </Link>
         ))}
      </div>
   );
};

export default ChatList;
