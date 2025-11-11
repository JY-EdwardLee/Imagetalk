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
    console.log('[createScheduleRemote] request:', req);
    console.log('[createScheduleRemote] response:', created);
    const toYmd = (iso) => ymd(iso);
    if (!created || typeof created !== "object") {
      throw new Error("일정 생성 API 응답이 올바르지 않습니다.");
    }
    const backendSid = Number(created?.schedule_id ?? created?.id);
    const item = {
      id: Number.isFinite(backendSid) ? backendSid : Date.now(),
      schedule_id: Number.isFinite(backendSid) ? backendSid : undefined,
      name: created.name ?? req.name,
      description: created.description ?? req.description,
      color: created.color ?? req.color,
      user_id: created.user_id ?? req.user_id,
      project_id: created.project_id ?? req.project_id ?? null,
      start: toYmd(created.start_date ?? req.start_date),
      end: toYmd(created.end_date ?? req.end_date),
      assigned_to: (() => {
        const raw = Array.isArray(created.assigned_to)
          ? created.assigned_to
          : Array.isArray(created.attendees)
          ? created.attendees
          : Array.isArray(req.attendees)
          ? req.attendees
          : req.user_id != null
          ? [req.user_id]
          : undefined;
        if (!Array.isArray(raw)) return undefined;
        return raw
          .map((x) => {
            if (typeof x === "number") return x;
            if (typeof x === "object" && x != null) return Number(x.user_id ?? x.id);
            return Number(x);
          })
          .filter(Number.isFinite);
      })(),
    };
    console.log('[createScheduleRemote] final item (before store):', item);
    const { schedules } = get();
    const next = [...schedules, item];
    set({ schedules: next });
    persistSchedules(next);
    
    // 백엔드가 schedule_id를 응답하지 않으므로, 생성 직후 전체 일정을 다시 불러와 병합
    // 이렇게 하면 schedule_id가 채워지고 새로고침 후에도 유지됨
    console.log('[createScheduleRemote] fetching updated schedules to get schedule_id...');
    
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
      ...(Array.isArray(req.attendees)
        ? {
            assigned_to: req.attendees
              .map((x) => {
                if (typeof x === "number") return x;
                if (typeof x === "object" && x != null) return Number(x.user_id ?? x.id);
                return Number(x);
              })
              .filter(Number.isFinite),
          }
        : {}),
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
        const sid = Number(s?.schedule_id ?? s?.id);
        const uid = s.user_id != null ? Number(s.user_id) : null;
        const pid = s.project_id != null ? Number(s.project_id) : null;
        if (!Number.isFinite(sid)) return null; // schedule_id 없으면 스킵
        // attendees(assigned_to) 우선순위:
        // 1) s.assigned_to
        // 2) s.attendees
        // 3) 프로젝트가 아닌 개인 일정일 때만 owner(uid)로 fallback
        //    프로젝트 일정은 참석자 정보가 없으면 undefined로 두어 '내 일정'에 잘못 포함되지 않도록 함
        let assignedCandidate;
        if (Array.isArray(s.assigned_to)) {
          assignedCandidate = s.assigned_to;
        } else if (Array.isArray(s.attendees)) {
          assignedCandidate = s.attendees;
        } else if (!Number.isFinite(pid) && Number.isFinite(uid)) {
          assignedCandidate = [uid];
        } else {
          assignedCandidate = undefined;
        }
        return {
          id: sid,
          schedule_id: sid,
          name: s.name || "",
          description: s.description || "",
          color: s.color || "#4184f7",
          user_id: Number.isFinite(uid) ? uid : null,
          project_id: Number.isFinite(pid) ? pid : null,
          start: ymd(s.start_date),
          end: ymd(s.end_date),
          assigned_to: Array.isArray(assignedCandidate)
            ? assignedCandidate
                .map((x) => {
                  // attendees가 객체 배열일 경우 user_id 추출
                  if (typeof x === "number") return x;
                  if (typeof x === "object" && x != null) {
                    return Number(x.user_id ?? x.id);
                  }
                  return Number(x);
                })
                .filter(Number.isFinite)
            : undefined,
        };
      })
      .filter(Boolean);

    const { schedules } = get();
    // 동일 schedule_id 기준으로 머지하되, 기존 정보가 더 풍부하면 보존
    const byId = new Map();
    for (const s of schedules) {
      if (s?.schedule_id != null) byId.set(s.schedule_id, { ...s });
    }
    for (const m of mapped) {
      const prev = byId.get(m.schedule_id);
      if (!prev) {
        byId.set(m.schedule_id, m);
        continue;
      }
      // 병합 규칙: project_id/assigned_to가 누락된 경우 기존 값을 보존
      const merged = {
        ...prev,
        ...m,
        project_id:
          m.project_id != null ? m.project_id : prev.project_id != null ? prev.project_id : null,
        assigned_to:
          Array.isArray(m.assigned_to) && m.assigned_to.length > 0
            ? m.assigned_to
            : Array.isArray(prev.assigned_to) && prev.assigned_to.length > 0
            ? prev.assigned_to
            : undefined,
      };
      byId.set(m.schedule_id, merged);
    }
    // 로컬 임시 항목(id만 있고 schedule_id 없음)은 제거
    const next = Array.from(byId.values());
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
