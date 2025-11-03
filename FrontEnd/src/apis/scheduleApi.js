import api, { handleApiError } from './Baseapi';

// 일정 생성: POST /api/schedule/producer/message/
// payload example:
// {
//   "project_id": 0,
//   "name": "string",
//   "description": "string",
//   "start_date": "2025-11-03T02:18:12.957Z",
//   "end_date": "2025-11-03T02:18:12.957Z",
//   "user_id": 0
// }
export const createSchedule = async (payload) => {
  try {
    const { data } = await api.post('/api/schedule/producer/message/', payload);
    return data;
  } catch (error) {
    const { message, status } = handleApiError(error);
    const err = new Error(message);
    err.status = status;
    throw err;
  }
};
