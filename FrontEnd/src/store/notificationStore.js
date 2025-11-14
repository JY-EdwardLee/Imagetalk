import { create } from 'zustand';
import { getUserNotifications, markNotificationAsRead, markAllNotificationsAsRead } from '../apis/notificationApi';
import { useAuthStore } from './auth';

function normalizeNotification(payload = {}) {
   const fallbackId = Date.now();
   return {
      notification_id: payload.notification_id ?? fallbackId,
      type: payload.type || 'UNKNOWN',
      title: payload.title || '',
      content: payload.content || '',
      related_id: payload.related_id ?? null,
      is_read: Boolean(payload.is_read),
      created_at: payload.created_at || new Date().toISOString(),
   };
}

export const useNotificationStore = create((set, get) => ({
   notifications: [],
   loading: false,
   error: null,
   panelOpen: false,
   lastFetchedAt: null,
   addNotification: payload => {
      const incoming = normalizeNotification(payload);
      set(state => {
         const existsIndex = state.notifications.findIndex(item => item.notification_id === incoming.notification_id);

         let nextNotifications;
         if (existsIndex >= 0) {
            nextNotifications = state.notifications.map(item =>
               item.notification_id === incoming.notification_id ? incoming : item,
            );
         } else {
            nextNotifications = [incoming, ...state.notifications];
         }

         nextNotifications.sort((a, b) => {
            const timeA = Date.parse(a.created_at) || 0;
            const timeB = Date.parse(b.created_at) || 0;
            return timeB - timeA;
         });

         return { notifications: nextNotifications };
      });
   },
   setNotifications: notificationList => {
      const normalized = Array.isArray(notificationList) ? notificationList.map(normalizeNotification) : [];
      normalized.sort((a, b) => {
         const timeA = Date.parse(a.created_at) || 0;
         const timeB = Date.parse(b.created_at) || 0;
         return timeB - timeA;
      });
      set({ notifications: normalized });
   },
   markAsRead: notificationId => {
      if (!notificationId) return;
      set(state => ({
         notifications: state.notifications.map(item =>
            item.notification_id === notificationId ? { ...item, is_read: true } : item,
         ),
      }));
   },
   markAllAsRead: () => {
      set(state => ({
         notifications: state.notifications.map(item => ({ ...item, is_read: true })),
      }));
   },
   removeNotification: notificationId => {
      if (!notificationId) return;
      set(state => ({
         notifications: state.notifications.filter(item => item.notification_id !== notificationId),
      }));
   },
   togglePanel: () => {
      set(state => ({ panelOpen: !state.panelOpen }));
   },
   setPanelOpen: panelOpen => {
      set({ panelOpen: Boolean(panelOpen) });
   },
   getUnreadCount: () => {
      return get().notifications.filter(item => !item.is_read).length;
   },
   fetchNotifications: async () => {
      const { user } = useAuthStore.getState();
      const userId = user?.user_id;
      if (!userId && userId !== 0) {
         set({ error: '사용자 정보가 없습니다.' });
         return;
      }

      set({ loading: true, error: null });
      try {
         const data = await getUserNotifications(userId);
         const list = Array.isArray(data?.notifications) ? data.notifications : [];
         get().setNotifications(list);
         set({ lastFetchedAt: new Date().toISOString() });
      } catch (error) {
         console.error('[notificationStore] fetch 실패', error);
         set({ error: error?.message || '알림을 불러오지 못했습니다.' });
      } finally {
         set({ loading: false });
      }
   },
   readNotification: async notificationId => {
      if (!notificationId) return;

      set(state => ({
         notifications: state.notifications.map(item =>
            item.notification_id === notificationId ? { ...item, is_read: true } : item,
         ),
      }));

      try {
         await markNotificationAsRead(notificationId);
      } catch (error) {
         console.error('[notificationStore] 읽음 처리 실패', error);
         set(state => ({
            notifications: state.notifications.map(item =>
               item.notification_id === notificationId ? { ...item, is_read: false } : item,
            ),
            error: error?.message || '알림 읽음 처리에 실패했습니다.',
         }));
      }
   },
   readAllNotifications: async () => {
      set(state => ({ notifications: state.notifications.map(item => ({ ...item, is_read: true })) }));

      try {
         await markAllNotificationsAsRead();
      } catch (error) {
         console.error('[notificationStore] 전체 읽음 처리 실패', error);
         set({ error: error?.message || '전체 알림 읽음 처리에 실패했습니다.' });
      }
   },
}));
