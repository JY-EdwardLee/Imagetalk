/**
 * 일정 관련 API 모듈
 */

import api from './Baseapi';

// 일정 생성 API
export const createSchedule = async schedule => {
   const path = '/schedule/producer/message/';
   try {
      console.debug('createSchedule: request', { path, payload: schedule });
      const res = await api.post(path, schedule);
      console.debug('createSchedule: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('createSchedule: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};

// 일정 수정 API
export const updateSchedule = async (schedule_id, schedule) => {
   const path = `/schedule/producer/message/${schedule_id}`;
   try {
      console.debug('updateSchedule: request', { path, payload: schedule });
      const res = await api.put(path, schedule);
      console.debug('updateSchedule: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('updateSchedule: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};

// 일정 삭제 API
export const deleteSchedule = async schedule_id => {
   const path = `/schedule/producer/message/${schedule_id}`;
   try {
      console.debug('deleteSchedule: request', { path });
      const res = await api.delete(path);
      console.debug('deleteSchedule: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('deleteSchedule: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};

// 사용자 일정 조회 API
export const getSchedule = async user_id => {
   const path = `/query/users/${user_id}/schedules`;
   try {
      console.debug('getSchedule: request', { path });
      const res = await api.get(path);
      console.debug('getSchedule: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('getSchedule: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};

// 프로젝트 일정 조회 API
export const getProjectSchedules = async project_id => {
   const path = `/query/projects/${project_id}/schedules`;
   try {
      console.debug('getProjectSchedules: request', { path });
      const res = await api.get(path);
      console.debug('getProjectSchedules: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('getProjectSchedules: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};

// 프로젝트 멤버 조회 API
export const getProjectMembers = async project_id => {
   const path = `/query/projects/${project_id}/members`;
   try {
      console.debug('getProjectMembers: request', { path });
      const res = await api.get(path);
      console.debug('getProjectMembers: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('getProjectMembers: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};

// 일정 상세 정보 조회 API
export const getScheduleDetail = async schedule_id => {
   const path = `/query/schedules/${schedule_id}/users`;
   try {
      console.debug('getScheduleDetail: request', { path });
      const res = await api.get(path);
      console.debug('getScheduleDetail: success', { path, data: res.data });
      return res.data;
   } catch (err) {
      console.error('getScheduleDetail: error', {
         path,
         name: err?.name,
         message: err?.message,
         status: err?.response?.status,
         data: err?.response?.data,
      });
      throw err;
   }
};
