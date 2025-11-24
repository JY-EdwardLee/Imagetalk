import { create } from "zustand";
import {
  createSchedule as apiCreate,
  updateSchedule as apiUpdate,
  deleteSchedule as apiDelete,
} from "../apis/scheduleApi";

const ymd = (d) => {
  try {
    if (!d) return "";
    // If it's a string, extract the YYYY-MM-DD portion directly to avoid TZ shifts
    if (typeof d === "string") {
      // ISO-like or date-only string
      const m = d.match(/^(\d{4}-\d{2}-\d{2})/);
      if (m) return m[1];
    }
    // If it's a Date or parsable to Date, use UTC getters to avoid local offset changes
    const date = d instanceof Date ? d : new Date(d);
    if (isNaN(date.getTime())) return "";
    const y = date.getUTCFullYear();
    const m = String(date.getUTCMonth() + 1).padStart(2, "0");
    const day = String(date.getUTCDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  } catch {
    return "";
  }
};


export const useScheduleStore = create((set, get) => ({
  schedules: [],

  // 읽기 편의 셀렉터
  getByProject: (projectId) => {
    const { schedules } = get();
    if (projectId == null) return schedules;
    const pid = Number(projectId);
    return schedules.filter(
      (s) => s.project_id == null || Number(s.project_id) === pid,
    );
  },

  // 추가 (API 성공 후 호출 권장)
  addSchedule: (item) => {
    const { schedules } = get();
    // 고유한 ID 생성을 위해 기존 최대 ID + 1 사용
    const maxId = schedules.length > 0 ? Math.max(...schedules.map(s => s.id)) : 0;
    const id = item?.schedule_id ?? item?.id ?? maxId + 1;
    const nextItem = { id, ...item };
    const next = [...schedules, nextItem];
    set({ schedules: next });
    return nextItem;
  },

  // 수정
  updateScheduleLocal: (id, patch) => {
    const { schedules } = get();
    const next = schedules.map((s) =>
      s.id === id ? { ...s, ...patch, id: s.id } : s,
    );
    set({ schedules: next });
  },

  // 삭제
  removeScheduleLocal: (id) => {
    const { schedules } = get();
    const next = schedules.filter((s) => s.id !== id);
    set({ schedules: next });
  },

  // 원격 생성 후 로컬 반영
  createScheduleRemote: async (req) => {
    const created = await apiCreate(req);
    const toYmd = (iso) => ymd(iso);
    const { schedules } = get();
    const maxId = schedules.length > 0 ? Math.max(...schedules.map(s => s.id)) : 0;
    
    const item =
      created && typeof created === "object"
        ? {
            id: created.id ?? maxId + 1,
            schedule_id: created.id,
            name: created.name ?? req.name,
            description: created.description ?? req.description,
            color: created.color ?? req.color,
            user_id: created.user_id ?? req.user_id,
            project_id: created.project_id ?? req.project_id ?? null,
            start: toYmd(created.start_date ?? req.start_date),
            end: toYmd(created.end_date ?? req.end_date),
            assigned_to: req.attendees || [], // attendees를 assigned_to로 저장
          }
        : {
            id: maxId + 1,
            name: req.name,
            description: req.description,
            color: req.color,
            user_id: req.user_id,
            project_id: req.project_id ?? null,
            start: toYmd(req.start_date),
            end: toYmd(req.end_date),
            assigned_to: req.attendees || [], // attendees를 assigned_to로 저장
          };
    const next = [...schedules, item];
    set({ schedules: next });
    return item;
  },

  // 원격 수정 후 로컬 반영
  updateScheduleRemote: async (backendId, req, localId) => {
    await apiUpdate(backendId, req);
    const patch = {
      name: req.name,
      description: req.description,
      color: req.color,
      start: ymd(req.start_date),
      end: ymd(req.end_date),
      // if attendees provided, reflect as assigned_to in local list item
      ...(Array.isArray(req.attendees) ? { assigned_to: req.attendees } : {}),
      ...(req.project_id != null ? { project_id: req.project_id } : {}),
    };
    const targetId = localId ?? backendId;
    const { schedules } = get();
    const next = schedules.map((s) =>
      s.id === targetId || s.schedule_id === backendId ? { ...s, ...patch } : s,
    );
    set({ schedules: next });
  },

  // 원격 삭제 후 로컬 반영
  deleteScheduleRemote: async (backendId, localId) => {
    await apiDelete(backendId);
    const { schedules } = get();
    const next = schedules.filter(
      (s) => s.id !== localId && s.schedule_id !== backendId,
    );
    set({ schedules: next });
  },

  // 백엔드 응답으로 데이터 교체
  mergeFromApi: (list) => {
    const incoming = Array.isArray(list) ? list : [];
    
    const mapped = incoming
      .filter((s) => s && typeof s === "object")
      .map((s) => {
        const sid = Number(s.schedule_id); // schedule_id를 기본 ID로 사용
        const uid = s.user_id != null ? Number(s.user_id) : null;
        const pid = s.project_id != null ? Number(s.project_id) : null;
        // Normalize assigned_to as array of numeric user IDs
        let assigned = [];
        if (Array.isArray(s.attendees)) {
          assigned = s.attendees
            .map((a) => Number(a?.user_id))
            .filter((n) => Number.isFinite(n));
        } else if (Array.isArray(s.assigned_to)) {
          assigned = s.assigned_to
            .map((id) => Number(id))
            .filter((n) => Number.isFinite(n));
        }
        return {
          id: Number.isFinite(sid) ? sid : Date.now(), // schedule_id를 key로 사용
          schedule_id: Number.isFinite(sid) ? sid : undefined,
          name: s.name || "",
          description: s.description || "",
          color: s.color || "#4184f7",
          user_id: Number.isFinite(uid) ? uid : null,
          project_id: Number.isFinite(pid) ? pid : null,
          start: ymd(s.start_date),
          end: ymd(s.end_date),
          assigned_to: assigned,
        };
      });

    // API 데이터로 완전히 교체
    set({ schedules: mapped });
  },

  // 특정 프로젝트의 모든 스케줄 삭제
  removeSchedulesByProject: (projectId) => {
    const { schedules } = get();
    const pid = Number(projectId);
    const next = schedules.filter(
      (s) => s.project_id == null || Number(s.project_id) !== pid,
    );
    set({ schedules: next });
  },
}));
