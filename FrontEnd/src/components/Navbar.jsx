// 네비게이션바
import { useMemo } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/auth';
import { useNotificationStore } from '../store/notificationStore';
import * as authApi from '../apis/authApi.js';
import Logo from '../assets/logo 4.png';
import NotificationIcon from '../assets/notification.png';
import NotificationPanel from './NotificationPanel.jsx';

const Navbar = () => {
   const navigate = useNavigate();
   const logout = useAuthStore(s => s.logout);
   const isAuthenticated = useAuthStore(s => s.isAuthenticated);
   const setLoginModalOpen = useAuthStore(s => s.setLoginModalOpen);
   const toggleNotificationPanel = useNotificationStore(s => s.togglePanel);
   const notificationPanelOpen = useNotificationStore(s => s.panelOpen);
   const notifications = useNotificationStore(s => s.notifications);
   const fetchNotifications = useNotificationStore(s => s.fetchNotifications);
   const loadingNotifications = useNotificationStore(s => s.loading);
   const notificationError = useNotificationStore(s => s.error);
   const readNotification = useNotificationStore(s => s.readNotification);
   const readAllNotifications = useNotificationStore(s => s.readAllNotifications);
   const setNotificationPanelOpen = useNotificationStore(s => s.setPanelOpen);

   const unreadCount = useMemo(() => notifications.filter(notif => !notif.is_read).length, [notifications]);

   const handleNotificationClick = () => {
      if (!notificationPanelOpen) {
         void fetchNotifications();
      }
      toggleNotificationPanel();
   };

   const handleNotificationSelect = notification => {
      if (!notification) return;

      const targetId = notification.notification_id;
      if (targetId) {
         void readNotification(targetId);
      }

      setNotificationPanelOpen(false);

      if (notification.type === 'FRIEND_REQUEST' || notification.type === 'FRIEND_REQUEST_ACCEPTED') {
         navigate('/friend');
         return;
      }

      if (notification.type === 'SCHEDULE_ENDING') {
         const relatedId = notification.related_id;
         if (relatedId != null) {
            navigate('/daily', { state: { scheduleId: relatedId } });
         } else {
            navigate('/daily');
         }
      }
   };

   const actionButtonStyle = {
      padding: '4px 12px',
      fontSize: '14px',
      color: '#666',
      backgroundColor: 'transparent',
      border: '1px solid #ddd',
      borderRadius: '4px',
      cursor: 'pointer',
   };

   const handleLogout = async () => {
      try {
         // 서버에 로그아웃 API 호출
         await authApi.logout();
      } catch (error) {
         console.error('로그아웃 API 호출 실패:', error);
         // API 호출 실패해도 클라이언트 로그아웃은 진행
      } finally {
         // 클라이언트 상태 초기화
         logout();
         navigate('/login', { replace: true });
      }
   };

   return (
      <nav
         style={{
            display: 'flex',
            gap: '12px',
            padding: '13px 23px',
            borderBottom: '1px solid #c3c1c13d',
            alignItems: 'center',
            background: 'rgba(255, 255, 255, 0.8)',
            backdropFilter: 'blur(12px)',
            WebkitBackdropFilter: 'blur(12px)',
            position: 'sticky',
            top: 0,
            zIndex: 10,
         }}>
         <button
            onClick={() => navigate('/')}
            aria-label="home"
            style={{
               border: 'none',
               background: 'transparent',
               padding: 0,
               cursor: 'pointer',
               display: 'flex',
               alignItems: 'center',
               marginRight: 8,
            }}>
            <img src={Logo} alt="IMAGE talk" style={{ height: 28 }} />
         </button>
         {/* <NavLink
        to="/chatlist"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        채팅
      </NavLink>
      <NavLink
        to="/friend"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        친구
      </NavLink>
      <NavLink
        to="/daily"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        일정
      </NavLink>
      <NavLink
        to="/storage"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        보관함
      </NavLink> */}
         <div
            style={{
               marginLeft: 'auto',
               display: 'flex',
               alignItems: 'center',
               gap: 8,
            }}>
            {isAuthenticated && (
               <div style={{ position: 'relative' }}>
                  <button
                     onClick={handleNotificationClick}
                     aria-label={notificationPanelOpen ? '알림 닫기' : '알림 보기'}
                     style={{
                        borderRadius: '999px',
                        width: 40,
                        height: 40,
                        padding: 4,
                        backgroundColor: notificationPanelOpen ? '#f5f5f5' : 'transparent',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        transition: 'background-color 0.2s',
                     }}>
                     <img src={NotificationIcon} alt="알림" style={{ width: 20, height: 20, objectFit: 'contain' }} />
                  </button>
                  {unreadCount > 0 && (
                     <span
                        style={{
                           position: 'absolute',
                           top: -2,
                           right: -2,
                           minWidth: 18,
                           height: 18,
                           padding: '0 4px',
                           borderRadius: 9,
                           backgroundColor: '#ff4d4f',
                           color: '#fff',
                           fontSize: 11,
                           fontWeight: 600,
                           lineHeight: '18px',
                           textAlign: 'center',
                        }}>
                        {unreadCount > 99 ? '99+' : unreadCount}
                     </span>
                  )}
                  {notificationPanelOpen && (
                     <NotificationPanel
                        notifications={notifications}
                        loading={loadingNotifications}
                        error={notificationError}
                        onSelect={handleNotificationSelect}
                        onMarkAll={() => {
                           void readAllNotifications();
                        }}
                     />
                  )}
               </div>
            )}
            {isAuthenticated ? (
               <button
                  onClick={handleLogout}
                  style={actionButtonStyle}
                  onMouseOver={e => {
                     e.currentTarget.style.backgroundColor = '#f5f5f5';
                  }}
                  onMouseOut={e => {
                     e.currentTarget.style.backgroundColor = 'transparent';
                  }}>
                  로그아웃
               </button>
            ) : (
               <button
                  onClick={() => setLoginModalOpen(true)}
                  style={{
                     ...actionButtonStyle,
                     marginLeft: 'auto',
                  }}
                  onMouseOver={e => {
                     e.currentTarget.style.backgroundColor = '#f5f5f5';
                  }}
                  onMouseOut={e => {
                     e.currentTarget.style.backgroundColor = 'transparent';
                  }}>
                  로그인
               </button>
            )}
         </div>
      </nav>
   );
};

export default Navbar;
