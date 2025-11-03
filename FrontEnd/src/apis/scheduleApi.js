/**
 * 일정 관련 API 모듈
 */

import { getAuthHeaders } from './Baseapi';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://dev.ssafy-playcon.co.kr/api';

// 일정 생성 API
export const createSchedule = async schedule => {
   const url = `${API_BASE_URL}/schedule/producer/message/`;
   try {
      console.debug('createSchedule: request', { url, payload: schedule });
      const res = await fetch(url, {
         method: 'POST',
         credentials: 'include',
         headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
         body: JSON.stringify(schedule),
      });
      if (!res.ok) {
         const text = await res.text().catch(() => '');
         console.error('createSchedule: response not ok', {
            url,
            status: res.status,
            statusText: res.statusText,
            body: text,
         });
         throw new Error(`createSchedule failed: ${res.status}`);
      }
      const data = await res.json();
      console.debug('createSchedule: success', { url, data });
      return data;
   } catch (err) {
      console.error('createSchedule: network error', {
         url,
         name: err?.name,
         message: err?.message,
         stack: err?.stack,
      });
      throw err;
   }
};

// 일정 수정 API
export const updateSchedule = async (schedule_id, schedule) => {
   const url = `${API_BASE_URL}/schedule/producer/message/${schedule_id}/`;
   try {
      console.debug('updateSchedule: request', { url, payload: schedule });
      const res = await fetch(url, {
         method: 'PUT',
         credentials: 'include',
         headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
         body: JSON.stringify(schedule),
      });
      if (!res.ok) {
         const text = await res.text().catch(() => '');
         console.error('updateSchedule: response not ok', {
            url,
            status: res.status,
            statusText: res.statusText,
            body: text,
         });
         throw new Error(`updateSchedule failed: ${res.status}`);
      }
      const data = await res.json();
      console.debug('updateSchedule: success', { url, data });
      return data;
   } catch (err) {
      console.error('updateSchedule: network error', {
         url,
         name: err?.name,
         message: err?.message,
         stack: err?.stack,
      });
      throw err;
   }
};

// 일정 삭제 API
export const deleteSchedule = async schedule_id => {
   const url = `${API_BASE_URL}/schedule/producer/message/${schedule_id}/`;
   try {
      console.debug('deleteSchedule: request', { url });
      const res = await fetch(url, {
         method: 'DELETE',
         credentials: 'include',
         headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      });
      if (!res.ok) {
         const text = await res.text().catch(() => '');
         console.error('deleteSchedule: response not ok', {
            url,
            status: res.status,
            statusText: res.statusText,
            body: text,
         });
         throw new Error(`deleteSchedule failed: ${res.status}`);
      }
      const data = await res.json();
      console.debug('deleteSchedule: success', { url, data });
      return data;
   } catch (err) {
      console.error('deleteSchedule: network error', {
         url,
         name: err?.name,
         message: err?.message,
         stack: err?.stack,
      });
      throw err;
   }
};
