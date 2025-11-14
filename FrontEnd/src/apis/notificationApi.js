import { queryApi, api } from './Baseapi.js';

/**
 * 사용자 알림 목록 조회
 * @param {number|string} userId - 사용자 ID
 * @returns {Promise<{ user_id: number; notifications: Array<object> }>} 응답 데이터
 */
export async function getUserNotifications(userId) {
   if (!userId && userId !== 0) {
      throw new Error('userId가 필요합니다.');
   }

   const response = await queryApi.get(`/users/${userId}/notifications`);
   return response.data;
}

/**
 * 단일 알림 읽음 처리
 * @param {number|string} notificationId - 알림 ID
 */
export async function markNotificationAsRead(notificationId) {
   if (!notificationId && notificationId !== 0) {
      throw new Error('notificationId가 필요합니다.');
   }

   await api.patch(`/chat/notifications/${notificationId}/read`);
}

/**
 * 모든 알림 읽음 처리
 */
export async function markAllNotificationsAsRead() {
   await api.patch('/chat/notifications/read-all');
}
