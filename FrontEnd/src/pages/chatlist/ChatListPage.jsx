// 채팅 목록 페이지
import ProjectCreateModal from './ProjectCreateModal';
import InviteModal from './InviteModal';
import ChatTab from './ChatTab';
import ChatList from './ChatList';
import { useEffect, useMemo, useState, useCallback } from 'react';
import { fetchProjects as apiFetchProjects } from '../../apis/chatApi';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import './ChatListPage.css';

const ChatListPage = () => {
   const me = useUserStore(s => s.me);
   const getProjects = useCallback(async () => {
      const data = await apiFetchProjects(me?.user_id);
      return Array.isArray(data?.projects) ? data.projects : [];
   }, [me?.user_id]);
   const [activeTab, setActiveTab] = useState('all'); // all | project | dm
   const [inviteOpen, setInviteOpen] = useState(false);
   const [projectOpen, setProjectOpen] = useState(false);
   // 새로운 초대 알림 여부. true면 탭 우측 메일 아이콘에 'N' 뱃지
   const [hasNewInvite] = useState(true);

   // 전역 채팅 스토어 사용
   const chats = useChatStore(s => s.chats);
   const messages = useChatStore(s => s.messages);
   const recomputeChatsMeta = useChatStore(s => s.recomputeChatsMeta);
   const addProjectChat = useChatStore(s => s.addProjectChat);
   const setChatParticipants = useChatStore(s => s.setChatParticipants);
   const hydrateProjects = useChatStore(s => s.hydrateProjects);
   const friends = useUserStore(s => s.friends);
   const profiles = useUserStore(s => s.profiles);

   const filtered = useMemo(() => {
      const base =
         activeTab === 'project'
            ? chats.filter(c => c.type === 'project')
            : activeTab === 'dm'
              ? chats.filter(c => c.type === 'dm')
              : chats;
      return [...base].sort((a, b) => (b.lastTs || 0) - (a.lastTs || 0));
   }, [activeTab, chats]);

   const handleCreateProject = async payload => {
      try {
         const { name, invited_user_ids } = payload || {};
         // 백엔드에 프로젝트 생성 엔드포인트가 없으므로 로컬로만 생성 처리
         const chat = addProjectChat({ name: name || '새 프로젝트' });
         if (chat?.id && Array.isArray(invited_user_ids)) {
            const ids = invited_user_ids.map(x => Number(x)).filter(x => !isNaN(x));
            const resolve = uid => {
               const p = profiles?.[uid] || friends?.find?.(f => f.user_id === uid);
               if (p)
                  return {
                     user_id: uid,
                     id: uid,
                     name: p.name,
                     nickname: p.nickname ?? p.name,
                     profile_image: p.profile_image ?? '',
                  };
               return { user_id: uid, id: uid };
            };
            const participants = ids.map(uid => resolve(uid));
            setChatParticipants?.(chat.id, participants);
         }
      } catch {
         // 네트워크 이슈 시에도 로컬 생성으로 폴백
         const { name, invited_user_ids } = payload || {};
         const chat = addProjectChat({ name: name || '새 프로젝트' });
         if (chat?.id && Array.isArray(invited_user_ids)) {
            const ids = invited_user_ids.map(x => Number(x)).filter(x => !isNaN(x));
            const resolve = uid => {
               const p = profiles?.[uid] || friends?.find?.(f => f.user_id === uid);
               if (p)
                  return {
                     user_id: uid,
                     id: uid,
                     name: p.name,
                     nickname: p.nickname ?? p.name,
                     profile_image: p.profile_image ?? '',
                  };
               return { user_id: uid, id: uid };
            };
            const participants = ids.map(uid => resolve(uid));
            setChatParticipants?.(chat.id, participants);
         }
      } finally {
         setProjectOpen(false);
      }
   };

   // 메시지 변경 시 각 채팅방의 lastTime/lastTs를 최신 메시지 기준으로 재계산
   useEffect(() => {
      recomputeChatsMeta();
   }, [messages, recomputeChatsMeta]);

   // 최초 마운트 시에도 한번 재계산하여 저장된 '방금' 등의 값을 정정
   useEffect(() => {
      recomputeChatsMeta();
   }, [recomputeChatsMeta]);

   // 최초 진입 시 서버 프로젝트 목록 동기화
   useEffect(() => {
      const run = async () => {
         try {
            const projects = await getProjects();
            hydrateProjects(projects);
         } catch (err) {
            console.error('Failed to fetch projects:', err);
         }
      };
      run();
   }, [hydrateProjects, getProjects]);

   return (
      <div className="chatlist-page">
         <div className="chatlist-page__header">
            <ChatTab activeTab={activeTab} onChangeTab={setActiveTab} />
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
               <button
                  aria-label="프로젝트 생성"
                  className="chatlist-page__create-btn"
                  onClick={() => setProjectOpen(true)}>
                  프로젝트 생성
               </button>
               <button
                  aria-label="초대 알림"
                  title="초대 알림"
                  className="chatlist-page__invite-btn"
                  onClick={() => setInviteOpen(true)}>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#333" strokeWidth="2">
                     <rect x="3" y="5" width="18" height="14" rx="2" ry="2"></rect>
                     <polyline points="3,7 12,13 21,7"></polyline>
                  </svg>
                  {hasNewInvite && <span className="chatlist-page__invite-badge">N</span>}
               </button>
            </div>
         </div>

         {filtered.length === 0 ? (
            <div className="chatlist-page__empty" style={{ padding: 24, color: '#777', textAlign: 'center' }}>
               채팅이 없습니다
            </div>
         ) : (
            <ChatList items={filtered} />
         )}

         {inviteOpen && <InviteModal onClose={() => setInviteOpen(false)} />}
         {projectOpen && <ProjectCreateModal onClose={() => setProjectOpen(false)} onCreate={handleCreateProject} />}
      </div>
   );
};

export default ChatListPage;
