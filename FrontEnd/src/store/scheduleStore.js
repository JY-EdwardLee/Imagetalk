import { create } from "zustand";
import {
  createSchedule as apiCreate,
  updateSchedule as apiUpdate,
  deleteSchedule as apiDelete,
} from "../apis/scheduleApi";

const STORAGE_KEY = "schedules";
const LEGACY_KEY = "plans";

const ymd = (d) => {
  try {
    if (!d) return "";
    const date = d instanceof Date ? d : new Date(d);
    if (isNaN(date.getTime())) return "";
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  } catch {
    return "";
  }
};

const loadLegacyPlans = () => {
  try {
    const raw = localStorage.getItem(LEGACY_KEY);
    if (!raw) return [];
    const arr = JSON.parse(raw);
    if (!Array.isArray(arr)) return [];
    return arr.map((p) => ({
      id: p?.schedule_id ?? p?.id ?? Date.now(),
      schedule_id: p?.schedule_id,
      name: p?.name ?? p?.title ?? "",
      description: p?.description ?? p?.memo ?? "",
      color: p?.color ?? "#4184f7",
      user_id: p?.user_id ?? null,
      project_id: p?.project_id ?? null,
      start: p?.start ?? ymd(p?.start_date),
      end: p?.end ?? ymd(p?.end_date ?? p?.start_date),
      time: p?.time,
      assigned_to: Array.isArray(p?.assigned_to) ? p.assigned_to : undefined,
    }));
  } catch {
    return [];
  }
};

const loadSchedules = () => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw) || [];
  } catch {
    /* ignore */
  }
  // try migrate from legacy 'plans'
  const migrated = loadLegacyPlans();
  if (migrated.length) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(migrated));
      // optional: do not delete legacy immediately to be safe
    } catch {
      /* ignore */
    }
  }
  return migrated;
};

const persistSchedules = (items) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    /* ignore */
  }
};

export const useScheduleStore = create((set, get) => ({
  schedules: loadSchedules(),

  // 읽기 편의 셀렉터
  getByProject: (projectId) => {
    const { schedules } = get();
    if (projectId == null) return schedules;
    const pid = Number(projectId);
    return schedules.filter(
      (s) => s.project_id == null || Number(s.project_id) === pid,
    );
  },

  // 로컬 추가 (API 성공 후 호출 권장)
  addSchedule: (item) => {
    const { schedules } = get();
    const id = item?.schedule_id ?? item?.id ?? Date.now();
    const nextItem = { id, ...item };
    const next = [...schedules, nextItem];
    set({ schedules: next });
    persistSchedules(next);
    return nextItem;
  },

  // 로컬 수정
  updateScheduleLocal: (id, patch) => {
    const { schedules } = get();
    const next = schedules.map((s) =>
      s.id === id ? { ...s, ...patch, id: s.id } : s,
    );
    set({ schedules: next });
    persistSchedules(next);
  },

  // 로컬 삭제
  removeScheduleLocal: (id) => {
    const { schedules } = get();
    const next = schedules.filter((s) => s.id !== id);
    set({ schedules: next });
    persistSchedules(next);
  },

  // 원격 생성 후 로컬 반영
  createScheduleRemote: async (req) => {
    const created = await apiCreate(req);
    const toYmd = (iso) => ymd(iso);
    const item =
      created && typeof created === "object"
        ? {
            id: created.id ?? Date.now(),
            schedule_id: created.id,
            name: created.name ?? req.name,
            description: created.description ?? req.description,
            color: created.color ?? req.color,
            user_id: created.user_id ?? req.user_id,
            project_id: created.project_id ?? req.project_id ?? null,
            start: toYmd(created.start_date ?? req.start_date),
            end: toYmd(created.end_date ?? req.end_date),
          }
        : {
            id: Date.now(),
            name: req.name,
            description: req.description,
            color: req.color,
            user_id: req.user_id,
            project_id: req.project_id ?? null,
            start: toYmd(req.start_date),
            end: toYmd(req.end_date),
          };
    const { schedules } = get();
    const next = [...schedules, item];
    set({ schedules: next });
    persistSchedules(next);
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
    };
    const targetId = localId ?? backendId;
    const { schedules } = get();
    const next = schedules.map((s) =>
      s.id === targetId || s.schedule_id === backendId ? { ...s, ...patch } : s,
    );
    set({ schedules: next });
    persistSchedules(next);
  },

  // 원격 삭제 후 로컬 반영
  deleteScheduleRemote: async (backendId, localId) => {
    await apiDelete(backendId);
    const { schedules } = get();
    const next = schedules.filter(
      (s) => s.id !== localId && s.schedule_id !== backendId,
    );
    set({ schedules: next });
    persistSchedules(next);
  },

  // 백엔드 응답 병합
  mergeFromApi: (list) => {
    const incoming = Array.isArray(list) ? list : [];
    const mapped = incoming
      .filter((s) => s && typeof s === "object")
      .map((s) => {
        const sid = Number(s.id);
        const uid = s.user_id != null ? Number(s.user_id) : null;
        const pid = s.project_id != null ? Number(s.project_id) : null;
        return {
          id: Number.isFinite(sid) ? sid : Date.now(), // 키 용도
          schedule_id: Number.isFinite(sid) ? sid : undefined,
          name: s.name || "",
          description: s.description || "",
          color: s.color || "#4184f7",
          user_id: Number.isFinite(uid) ? uid : null,
          project_id: Number.isFinite(pid) ? pid : null,
          start: ymd(s.start_date),
          end: ymd(s.end_date),
        };
      });

    const { schedules } = get();
    // 동일 schedule_id는 덮어쓰기
    const base = schedules.filter(
      (p) =>
        !mapped.some(
          (m) => m.schedule_id != null && m.schedule_id === p.schedule_id,
        ),
    );
    const next = [...base, ...mapped];
    set({ schedules: next });
    persistSchedules(next);
  },

  // 특정 프로젝트의 모든 스케줄 삭제
  removeSchedulesByProject: (projectId) => {
    const { schedules } = get();
    const pid = Number(projectId);
    const next = schedules.filter(
      (s) => s.project_id == null || Number(s.project_id) !== pid,
    );
    set({ schedules: next });
    persistSchedules(next);
  },
}));
