import './NotificationPanel.css';

const NotificationPanel = ({ notifications, loading, error, onSelect, onMarkAll }) => {
   const unreadNotifications = Array.isArray(notifications)
      ? notifications.filter(notification => !notification?.is_read)
      : [];

   return (
      <div className="notification-panel">
         <div className="notification-panel__header">
            <span className="notification-panel__title">알림</span>
            {unreadNotifications.length > 0 && (
               <button type="button" onClick={onMarkAll} className="notification-panel__mark-all">
                  모두 읽음
               </button>
            )}
         </div>
         <div className="notification-panel__list">
            {loading && (
               <div className="notification-panel__state notification-panel__state--loading">
                  알림을 불러오는 중입니다…
               </div>
            )}
            {!loading && error && (
               <div className="notification-panel__state notification-panel__state--error">
                  알림을 불러오지 못했습니다.
                  <br />
                  다시 시도해 주세요.
               </div>
            )}
            {!loading && !error && unreadNotifications.length === 0 && (
               <div className="notification-panel__state notification-panel__state--empty">
                  아직 도착한 알림이 없습니다.
               </div>
            )}
            {!loading &&
               !error &&
               unreadNotifications.map(notification => {
                  const isRead = Boolean(notification.is_read);
                  const stateClass = isRead
                     ? 'notification-panel__item notification-panel__item--read'
                     : 'notification-panel__item notification-panel__item--unread';

                  return (
                     <button
                        key={notification.notification_id}
                        type="button"
                        className={stateClass}
                        onClick={() => onSelect?.(notification)}>
                        <span className="notification-panel__item-title">{notification.title || '알림'}</span>
                        <span className="notification-panel__item-content">{notification.content}</span>
                        <span className="notification-panel__item-date">
                           {notification.created_at ? new Date(notification.created_at).toLocaleString() : ''}
                        </span>
                     </button>
                  );
               })}
         </div>
      </div>
   );
};

NotificationPanel.defaultProps = {
   notifications: [],
   loading: false,
   error: null,
   onSelect: undefined,
   onMarkAll: undefined,
};

export default NotificationPanel;
