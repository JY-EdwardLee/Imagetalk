import { useEffect, useState, useCallback, useRef } from 'react';
import { useAuthStore } from '../../store/auth';
import Intro from '../../assets/intro.svg';
import ChatList from '../chatlist/ChatList';
import { useChatStore } from '../../store/chatStore';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import ChatRoom from '../chatroom/ChatRoom';
import ProjectCreateModal from '../chatlist/ProjectCreateModal';
import { useUserStore } from '../../store/userStore';
import { createProject } from '../../apis/chatApi';
import AddChatIcon from '../../assets/add_chat.png';
import SideNav from '../../components/SideNav';
import FriendPage from '../friend/FriendPage';
import PlanPage from '../daily/PlanPage';
import UserStoragePage from '../storage/UserStoragePage';
import { listMyChats } from '../../apis/chatApi';
import '../landing/LandingPage.css';

export default function Home() {
   const { projectId } = useParams();
   const navigate = useNavigate();
   const location = useLocation();
   const isAuthenticated = useAuthStore(s => s.isAuthenticated);

   const chats = useChatStore(s => s.chats) || [];
   const chatListOpen = useChatStore(s => s.chatListOpen);
   const chatListScrollTop = useChatStore(s => s.chatListScrollTop);
   const setChatListScrollTop = useChatStore(s => s.setChatListScrollTop);
   const [q, setQ] = useState('');
   const [projectOpen, setProjectOpen] = useState(false);
   const [channelOpen, setChannelOpen] = useState(true);
   const [dmOpen, setDmOpen] = useState(true);
   const listScrollRef = useRef(null);
   const landingRef = useRef(null);
   const [isNarrowChat, setIsNarrowChat] = useState(false);
   const [isMobileWidth, setIsMobileWidth] = useState(false);
   const [isEmbeddedLandingNarrow, setIsEmbeddedLandingNarrow] = useState(false);

   // Restore scroll position when the list is (re)rendered
   useEffect(() => {
      if (!chatListOpen) return;
      const el = listScrollRef.current;
      if (!el) return;
      try {
         // Defer to ensure children are laid out
         requestAnimationFrame(() => {
            try {
               el.scrollTop = Number(chatListScrollTop) || 0;
            } catch (error) {
               console.warn('Failed to set scroll position:', error);
            }
         });
      } catch (error) {
         console.warn('Failed to restore scroll position:', error);
      }
   }, [chatListOpen, chatListScrollTop, chats.length]);

   useEffect(() => {
      if (typeof window === 'undefined' || !window.matchMedia) return;
      const mq = window.matchMedia('(max-width: 820px)');
      const handler = e => setIsNarrowChat(e.matches);
      setIsNarrowChat(mq.matches);
      mq.addEventListener('change', handler);
      return () => mq.removeEventListener('change', handler);
   }, []);

   useEffect(() => {
      if (typeof window === 'undefined' || !window.matchMedia) return;
      const mq = window.matchMedia('(max-width: 431px)');
      const handler = e => setIsMobileWidth(e.matches);
      setIsMobileWidth(mq.matches);
      mq.addEventListener('change', handler);
      return () => mq.removeEventListener('change', handler);
   }, []);

   // filter by project name or participant names
   const match = room => {
      if (!q) return true;
      const term = q.trim().toLowerCase();
      if (!term) return true;

      // 채팅방 제목 검색
      if (
         String(room.name || '')
            .toLowerCase()
            .includes(term)
      )
         return true;

      // 참여자 검색 - 더 강력한 검색 로직
      const parts = Array.isArray(room.participants) ? room.participants : [];

      // 디버깅을 위한 로그 (실제 운영에서는 제거 가능)
      console.log(`Searching for "${term}" in room "${room.name}" with ${parts.length} participants`);

      for (const p of parts) {
         // 닉네임, 이름, 이메일 등 다양한 필드에서 검색
         const searchFields = [
            p?.nickname || '',
            p?.name || '',
            p?.email || '',
            String(p?.user_id || ''), // 사용자 ID로도 검색 가능
         ];

         for (const field of searchFields) {
            if (field && field.toLowerCase().includes(term)) {
               console.log(`Found match: ${field} in room ${room.name}`);
               return true;
            }
         }
      }

      return false;
   };

   const sortByLast = arr =>
      [...arr].sort((a, b) => {
         const aTs = a?.lastTs || 0;
         const bTs = b?.lastTs || 0;

         // 둘 다 대화 내용이 없으면 원래 순서 유지
         if (aTs === 0 && bTs === 0) return 0;
         // a만 대화 내용이 없으면 a를 뒤로
         if (aTs === 0) return 1;
         // b만 대화 내용이 없으면 b를 뒤로
         if (bTs === 0) return -1;
         // 둘 다 대화 내용이 있으면 최신 순으로 정렬
         return bTs - aTs;
      });
   const projects = sortByLast(chats.filter(c => !c.is_private && match(c)));
   const dms = sortByLast(chats.filter(c => c.is_private && match(c)));

   const hydrateProjects = useChatStore(s => s.hydrateProjects);
   const meId = useUserStore(s => s.me?.user_id);

   // 백엔드에서 채팅방 목록 가져오기
   useEffect(() => {
      if (isAuthenticated && meId) {
         const fetchChats = async () => {
            try {
               const res = await listMyChats(meId);
               if (res) {
                  hydrateProjects(res);
               }
            } catch (error) {
               console.error('채팅방 목록을 불러오는데 실패했습니다:', error);
            }
         };
         fetchChats();
      }
   }, [isAuthenticated, meId, hydrateProjects]);

   const handleCreateProject = useCallback(
      async payload => {
         try {
            const { name, description, participant_emails } = payload || {};
            const result = await createProject(meId, {
               name,
               description,
               participant_emails,
            });
            // 백엔드에서 반환한 project_id로 채팅방 목록 새로고침
            await hydrateProjects();
            return result; // ProjectCreateModal에서 navigate에 사용
         } catch (e) {
            console.error('프로젝트 생성 실패', e);
            throw e;
         }
      },
      [meId, hydrateProjects],
   );

   // projectId가 있을 때는 채팅방 리스트 자동 열기 제거 (사용자가 수동 제어)

   // 비로그인 상태는 App.jsx에서 처리

   const isChatRoute = location.pathname === '/chatlist' || location.pathname.startsWith('/chat');
   const hasProjectId = !!projectId;
   const hideMainForNarrowChatList = isNarrowChat && isChatRoute && chatListOpen && !hasProjectId;
   const showChatListAside = isChatRoute && chatListOpen && (!isNarrowChat || !hasProjectId);

   const path = location.pathname || '/';
   const isFriendRoute = path.startsWith('/friend');
   const isDailyRoute = path.startsWith('/daily');
   const isStorageRoute = path.startsWith('/storage');
   const showLandingHome = !projectId && !isFriendRoute && !isDailyRoute && !isStorageRoute;
   const shouldMeasureLanding = showLandingHome && showChatListAside;

   const updateEmbeddedLandingWidth = useCallback(() => {
      const el = landingRef.current;
      if (!el) {
         setIsEmbeddedLandingNarrow(false);
         return;
      }
      try {
         const rect = el.getBoundingClientRect ? el.getBoundingClientRect() : null;
         const width = rect ? rect.width : el.offsetWidth;
         setIsEmbeddedLandingNarrow(width > 0 && width < 1000);
      } catch {
         setIsEmbeddedLandingNarrow(false);
      }
   }, []);

   useEffect(() => {
      if (!shouldMeasureLanding) {
         setIsEmbeddedLandingNarrow(false);
         return;
      }
      updateEmbeddedLandingWidth();
      if (typeof window === 'undefined') return;
      const handleResize = () => {
         updateEmbeddedLandingWidth();
      };
      window.addEventListener('resize', handleResize);
      return () => window.removeEventListener('resize', handleResize);
   }, [shouldMeasureLanding, updateEmbeddedLandingWidth]);

   const isChatRoomRoute = isChatRoute && !!projectId;
   const hasBottomNav = isMobileWidth;
   const needsMainBottomPadding = hasBottomNav && !isChatRoomRoute && !isDailyRoute && !isStorageRoute;
   const mainOverflow = (() => {
      if (isMobileWidth) return 'visible';
      if (isChatRoomRoute) return 'hidden';
      if (showLandingHome) return 'hidden';
      return 'auto';
   })();
   const mainStyle = {
      flex: 1,
      position: 'relative',
      overflow: mainOverflow,
      display: isChatRoomRoute ? 'flex' : 'block',
      flexDirection: isChatRoomRoute ? 'column' : 'initial',
      height: isChatRoomRoute ? '100%' : 'auto',
      paddingBottom: needsMainBottomPadding ? '4.5rem' : 0,
   };

   const containerStyle = {
      display: 'flex',
      minHeight: isAuthenticated ? 'calc(100dvh - 3.0625rem)' : '100dvh',
      height: isChatRoomRoute ? (isAuthenticated ? 'calc(100dvh - 3.0625rem)' : '100dvh') : undefined,
      paddingLeft: isAuthenticated && !isMobileWidth ? 60 : 0,
   };

   return (
      <div style={containerStyle}>
         {/* 세로 아이콘 네비게이션 (로그인 시에만) */}
         {isAuthenticated && <SideNav />}

         {/* 채팅방 리스트 영역 (채널 선택 시만 표시) */}
         {showChatListAside && (
            <aside
               style={{
                  width: isNarrowChat ? '100%' : 320,
                  flex: isNarrowChat ? 1 : '0 0 auto',
                  background: '#ffffffff',
                  borderRight: '0.0625rem solid #e2e8f0',
                  padding: 12,
                  display: 'flex',
                  flexDirection: 'column',
                  position: 'relative',
               }}>
               <div
                  style={{
                     color: '#111',
                     fontSize: 12,
                     display: 'flex',
                     flexDirection: 'column',
                     gap: 6,
                     flex: 1,
                     minHeight: 0,
                  }}>
                  <div style={{ position: 'relative', margin: '0.25rem 0.5rem 0.75rem' }}>
                     <input
                        value={q}
                        onChange={e => setQ(e.target.value)}
                        placeholder="채팅방을 검색해보세요."
                        style={{
                           width: '100%',
                           border: '0.0625rem solid #d0d7e2',
                           background: '#ffffffff',
                           borderRadius: 10,
                           padding: '0.625rem 0.75rem',
                           outline: 'none',
                        }}
                     />
                  </div>
                  <div
                     className="nice-scroll"
                     style={{
                        overflowY: 'auto',
                        paddingRight: 2,
                        flex: 1,
                        paddingBottom: isMobileWidth ? '4.5rem' : 0,
                     }}
                     ref={listScrollRef}
                     onScroll={e => {
                        try {
                           const y = e.currentTarget?.scrollTop ?? 0;
                           setChatListScrollTop(y);
                        } catch (error) {
                           console.error('Failed to save scroll position:', error);
                        }
                     }}>
                     {/* 채널 섹션 */}
                     <div style={{ marginBottom: 12 }}>
                        <button
                           onClick={() => setChannelOpen(v => !v)}
                           style={{
                              width: '100%',
                              border: 0,
                              background: 'transparent',
                              padding: '0.5rem 0.25rem',
                              display: 'flex',
                              alignItems: 'center',
                              gap: 6,
                              cursor: 'pointer',
                              fontSize: 12,
                              fontWeight: 600,
                              color: '#111',
                           }}>
                           <span
                              style={{
                                 transform: channelOpen ? 'rotate(90deg)' : 'rotate(0deg)',
                                 transition: 'transform 0.2s',
                              }}>
                              ▶
                           </span>
                           채널
                        </button>
                        {channelOpen &&
                           (projects.length > 0 ? (
                              <ChatList items={projects} />
                           ) : (
                              <div style={{ padding: '0.75rem 0.5rem', fontSize: 11, color: '#999' }}>
                                 참여하고 있는 채널이 없습니다.
                              </div>
                           ))}
                     </div>

                     {/* DM 섹션 */}
                     <div style={{ marginBottom: 12 }}>
                        <button
                           onClick={() => setDmOpen(v => !v)}
                           style={{
                              width: '100%',
                              border: 0,
                              background: 'transparent',
                              padding: '0.5rem 0.25rem',
                              display: 'flex',
                              alignItems: 'center',
                              gap: 6,
                              cursor: 'pointer',
                              fontSize: 12,
                              fontWeight: 600,
                              color: '#111',
                           }}>
                           <span
                              style={{
                                 transform: dmOpen ? 'rotate(90deg)' : 'rotate(0deg)',
                                 transition: 'transform 0.2s',
                              }}>
                              ▶
                           </span>
                           DM
                        </button>
                        {dmOpen &&
                           (dms.length > 0 ? (
                              <ChatList items={dms} />
                           ) : (
                              <div style={{ padding: '0.75rem 0.5rem', fontSize: 11, color: '#999' }}>
                                 참여하고 있는 DM이 없습니다.
                              </div>
                           ))}
                     </div>
                  </div>
                  <button
                     onClick={() => setProjectOpen(true)}
                     title="새 채팅 만들기"
                     aria-label="새 채팅 만들기"
                     style={{
                        position: 'sticky',
                        right: 16,
                        bottom: isMobileWidth ? 90 : 40,
                        width: 50,
                        height: 50,
                        marginLeft: 'auto',
                        borderRadius: 12,
                        border: '0.0625rem solid #e2e8f0',
                        background: '#fff',
                        boxShadow: '0 0.375rem 1.5rem rgba(0,0,0,0.08)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                     }}>
                     <img src={AddChatIcon} alt="add chat" style={{ width: 24, height: 24 }} />
                  </button>
               </div>
            </aside>
         )}

         {/* 메인 콘텐츠 영역 */}
         {!hideMainForNarrowChatList && (
            <main style={mainStyle}>
               {(() => {
                  if (projectId) return <ChatRoom />;
                  if (path.startsWith('/friend')) return <FriendPage />;
                  if (path.startsWith('/daily')) return <PlanPage />;
                  if (path.startsWith('/storage')) return <UserStoragePage />;
                  // 채널 홈 (채팅방 선택 안 됨) - 랜딩 페이지와 동일한 UI
                  return (
                     <div
                        className={`landing-root ${isEmbeddedLandingNarrow ? 'landing-root--embedded-narrow' : ''}`}
                        style={{ flex: 1, height: '100%', position: 'relative' }}
                        ref={landingRef}>
                        <img src={Intro} alt="" aria-hidden className="landing-illustration" />
                        <section className="landing-section">
                           <div className="landing-title">
                              <span style={{ color: '#4E7AFE' }}>이미지톡</span>
                              <span>과 함께 </span>
                              <span style={{ color: '#4E7AFE' }}>어디서든 피드백</span>
                              <span>을 시작해보세요.</span>
                           </div>
                           <p className="landing-desc">이미지톡은 다국어 번역과 이미지 협업을 지원하는 메신저입니다.</p>
                           <div className="landing-actions">
                              <button onClick={() => setProjectOpen(true)} className="btn-primary">
                                 채팅생성
                              </button>
                              <button
                                 onClick={() => window.alert('멤버초대 기능은 추후 구현 예정입니다.')}
                                 className="btn-secondary">
                                 멤버초대
                              </button>
                              <button onClick={() => navigate('/friend')} className="btn-tertiary">
                                 DM보내기
                              </button>
                           </div>
                        </section>
                     </div>
                  );
               })()}
            </main>
         )}

         {projectOpen && <ProjectCreateModal onClose={() => setProjectOpen(false)} onCreate={handleCreateProject} />}
      </div>
   );
}
