/**
 * 일정 관련 API 모듈
 */

import { getAuthHeaders } from './Baseapi';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr/api';

// 일정 생성 API
export const createSchedule = async schedule => {
   const res = await fetch(`${API_BASE_URL}/schedule/producer/message`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify(schedule),
   });
   if (!res.ok) throw new Error(`createSchedule failed: ${res.status}`);
   return res.json();
};

// 일정 수정 API
export const updateSchedule = async (schedule_id, schedule) => {
   const res = await fetch(`${API_BASE_URL}/schedule/producer/message/${schedule_id}`, {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify(schedule),
   });
   if (!res.ok) throw new Error(`updateSchedule failed: ${res.status}`);
   return res.json();
};

// 일정 삭제 API
export const deleteSchedule = async schedule_id => {
   const res = await fetch(`${API_BASE_URL}/schedule/producer/message/${schedule_id}`, {
      method: 'DELETE',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
   });
   if (!res.ok) throw new Error(`deleteSchedule failed: ${res.status}`);
   return res.json();
};
