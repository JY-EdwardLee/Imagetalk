// 일정 페이지
import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import RcCalendar from "../../components/Calendar"; // react-calendar 래퍼 import
import DailyPlanList from "./DailyPlanList";
import PlanTab from "./PlanTab";
import { useChatStore } from "../../store/chatStore";
import { useScheduleStore } from "../../store/scheduleStore";
import { useUserStore } from "../../store/userStore";
import "./PlanPage.css";
import totalGetApi from "../../apis/totalGetApi";
import { listMyChats } from "../../apis/chatApi";

const fmt = (d) => {
  try {
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  } catch {
    return "";
  }
};

const PlanPage = () => {
  const { projectId } = useParams();
  const pid = projectId ? Number(projectId) : null;
  const [activeTab, setActiveTab] = useState(pid ? "channel" : "mine"); // mine | channel | all (UI만 유지)
  const [value, setValue] = useState(new Date());
  const navigate = useNavigate();
  const chat = useChatStore((s) =>
    pid ? s.chats.find((c) => c.id === pid) : null,
  );
  const me = useUserStore((s) => s.me);
  const myUserId = me?.user_id;
  const hydrateProjects = useChatStore((s) => s.hydrateProjects);
  const mergeFromApi = useScheduleStore((s) => s.mergeFromApi);
  const participants = useMemo(() => {
    if (!pid) return [];
    if (chat?.type === "dm") {
      return [
        { id: myUserId, name: me?.name || "나" },
        { id: 2, name: chat?.name || "상대" },
      ];
    }
    // 실제 프로젝트 참가자 정보 사용
    if (chat?.participants && chat.participants.length > 0) {
      return chat.participants.map(p => ({
        id: p.user_id,
        name: p.nickname || p.name || "알 수 없음"
      }));
    }
    // fallback: 나 자신만 포함
    return [
      { id: myUserId, name: me?.name || "나" }
    ];
  }, [pid, chat?.type, chat?.name, chat?.participants, me?.name, myUserId]);
  // 전역 plans에서 방별로 스코프
  const schedules = useScheduleStore((s) => s.schedules);
  const scopedPlans = useMemo(() => {
    if (!pid) return schedules; // 글로벌 경로(/daily): 전체 표시
    // 방 경로(/chat/:projectId/daily): 해당 방의 일정만 표시 (전역 일정 제외)
    return schedules.filter((p) => Number(p.project_id) === pid);
  }, [schedules, pid]);

  // activeTab에 따른 최종 표시 목록
  const viewPlans = useMemo(() => {
    if (activeTab === "mine") {
      return scopedPlans.filter((p) => {
        const isProject = p.project_id != null;
        const assignedOk =
          Array.isArray(p.assigned_to) && p.assigned_to.includes(myUserId);
        const personalOwnerOk =
          !isProject && p.user_id != null && Number(p.user_id) === Number(myUserId);
        // 디버깅: 프로젝트 일정만
        if (isProject) {
          console.log(`[schedule ${p.schedule_id} | project ${p.project_id}]`, {
            name: p.name,
            assigned_to: p.assigned_to,
            myUserId,
            assignedOk,
            willShow: assignedOk
          });
        }
        // 프로젝트 일정은 담당자일 때만 노출, 전역(개인) 일정은 내가 소유자일 때 노출
        return isProject ? assignedOk : (assignedOk || personalOwnerOk);
      });
    }
    if (activeTab === "channel") {
      if (pid) return scopedPlans; // 방 페이지는 이미 해당 방으로 제한됨
      // 글로벌 페이지: 채널 일정만
      return scopedPlans.filter((p) => p.project_id != null);
    }
    // all
    return scopedPlans;
  }, [activeTab, scopedPlans, myUserId, pid]);

  // 날짜별 카운트 계산
  const countsMap = useMemo(() => {
    const map = {};
    for (const p of viewPlans) {
      const start = new Date(p.start);
      const end = new Date(p.end);
      for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
        const k = fmt(d);
        map[k] = (map[k] || 0) + 1;
      }
    }
    return map;
  }, [viewPlans]);

  // 특정 날짜에 해당하는 일정 목록
  const dayPlans = useMemo(() => {
    const key = fmt(value);
    return viewPlans.filter((p) => key >= p.start && key <= p.end);
  }, [value, viewPlans]);

  // '내 일정만 보기' 탭에서만 내 일정 조회 API 호출
  useEffect(() => {
    if (activeTab !== "mine") return;
    const uid = Number(myUserId);
    if (!Number.isInteger(uid)) return;
    (async () => {
      try {
        const res = await totalGetApi.user.getUserSchedules(uid);
        const listRaw = Array.isArray(res?.schedules) ? res.schedules : [];
        // 사용자 일정 API는 참석자 배열이 비어 있을 수 있으므로, 내 일정 컨텍스트에서는 나 자신으로 보강
        const list = listRaw.map((s) => {
          const hasAssigned = Array.isArray(s?.assigned_to) && s.assigned_to.length > 0;
          const hasAttendees = Array.isArray(s?.attendees) && s.attendees.length > 0;
          const isProject = s?.project_id != null;
          if (hasAssigned || hasAttendees) return s;
          // Fallback only for non-project (global/personal) schedules
          return isProject ? s : { ...s, assigned_to: [uid] };
        });
        mergeFromApi(list);
      } catch (e) {
        console.debug("getUserSchedules failed", e);
      }
    })();
  }, [activeTab, myUserId, mergeFromApi]);

  // 프로젝트(채널) 페이지에서는 해당 프로젝트의 일정 조회
  useEffect(() => {
    if (!pid) return; // 전역 페이지는 패스
    (async () => {
      try {
        const res = await totalGetApi.project.getProjectSchedules(pid);
        const listRaw = Array.isArray(res?.schedules) ? res.schedules : Array.isArray(res) ? res : [];
        const list = listRaw.map((s) => ({
          ...s,
          // 백엔드가 project_id를 0 등으로 반환할 수 있어, 라우트의 pid로 강제 설정
          project_id: pid,
        }));
        mergeFromApi(list);
        // 프로젝트 일정 응답에는 attendees가 없으므로, 각 일정의 참석자를 별도로 보강
        // 백그라운드로 병렬 조회 후 스토어에 병합
        const ids = list.map((s) => Number(s?.schedule_id ?? s?.id)).filter(Number.isFinite);
        await Promise.all(
          ids.map(async (sid) => {
            try {
              const detail = await totalGetApi.schedule.getScheduleWithAttendees(sid);
              const raw =
                detail?.data?.attendees ||
                detail?.attendees ||
                detail?.data?.users ||
                detail?.users ||
                detail ||
                [];
              const attendees = Array.isArray(raw)
                ? raw
                    .map((u) => (typeof u === "number" ? u : u?.user_id))
                    .map((x) => Number(x))
                    .filter(Number.isFinite)
                : [];
              if (attendees.length > 0) {
                mergeFromApi([{ schedule_id: sid, attendees }]);
              }
            } catch (e) {
              // 참석자 보강 실패는 무시 (표시는 유지)
            }
          })
        );
        // 백엔드 인덱스 지연 대비: 내 일정도 함께 조회하여 누락된 프로젝트 일정이 있으면 채워 넣기
        const uid = Number(myUserId);
        if (Number.isInteger(uid)) {
          try {
            const userRes = await totalGetApi.user.getUserSchedules(uid);
            const userList = Array.isArray(userRes?.schedules) ? userRes.schedules : [];
            // 해당 프로젝트의 일정만 병합 (project_id가 pid이거나 0/"0"처럼 비정상 값은 pid로 보정)
            const filtered = userList.filter((s) => {
              const spid = Number(s?.project_id);
              return Number.isFinite(spid) && (spid === pid || spid === 0);
            });
            const patched = filtered.map((s) => ({ ...s, project_id: pid }));
            if (patched.length > 0) mergeFromApi(patched);
          } catch (e) {
            // 무시
          }
        }
      } catch (e) {
        console.debug("getProjectSchedules failed", e);
      }
    })();
  }, [pid, mergeFromApi, myUserId]);

  // 프로젝트 일정 페이지를 직접 새로고침했을 때 방 메타(제목)가 비어있는 경우 채팅 목록을 불러와 스토어를 보강
  useEffect(() => {
    const uid = Number(myUserId);
    if (!pid || !Number.isInteger(uid)) return;
    if (chat?.name) return; // 이미 제목 있으면 패스
    (async () => {
      try {
        const data = await listMyChats(uid);
        hydrateProjects?.(data);
      } catch (e) {
        console.debug("listMyChats in PlanPage failed", e);
      }
    })();
  }, [pid, myUserId, chat?.name, hydrateProjects]);

  // 캘린더 타일에 연속 막대 표시 (최대 3개 스택)
  const tileContent = ({ date, view }) => {
    if (view !== "month") return null;
    const k = fmt(date);
    const dayPlans = viewPlans.filter((p) => k >= p.start && k <= p.end);

    const maxSlots = 3;
    const slotHeight = 15;
    const keyOf = (p) =>
      String(
        p.id ??
          p.plan_id ??
          p.title ??
          p.name ??
          p.content ??
          `${p.start}-${p.end}`,
      );
    const hash = (s) => {
      let h = 0;
      for (let i = 0; i < s.length; i++) {
        h = (h << 5) - h + s.charCodeAt(i);
        h |= 0;
      }
      return Math.abs(h);
    };
    const slotBase = (p) => hash(keyOf(p)) % maxSlots;

    const parseColor = (c) => {
      if (!c) return [253, 236, 200];
      if (c.startsWith("#")) {
        const hex = c.replace("#", "");
        const n =
          hex.length === 3
            ? hex.split("").map((x) => parseInt(x + x, 16))
            : [
                parseInt(hex.slice(0, 2), 16),
                parseInt(hex.slice(2, 4), 16),
                parseInt(hex.slice(4, 6), 16),
              ];
        return n;
      }
      const m = c.match(/rgba?\((\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
      if (m) return [Number(m[1]), Number(m[2]), Number(m[3])];
      return [253, 236, 200];
    };
    const isLight = (c) => {
      const [r, g, b] = parseColor(c);
      const L =
        0.2126 * (r / 255) ** 2.2 +
        0.7152 * (g / 255) ** 2.2 +
        0.0722 * (b / 255) ** 2.2;
      return L > 0.6;
    };

    const sorted = dayPlans.slice().sort((a, b) => {
      const sa = slotBase(a),
        sb = slotBase(b);
      if (sa !== sb) return sa - sb;
      return keyOf(a).localeCompare(keyOf(b));
    });
    const taken = new Set();
    const bands = [];
    for (const p of sorted) {
      if (bands.length >= maxSlots) break;
      const base = slotBase(p);
      let s = base,
        tries = 0;
      while (taken.has(s) && tries < maxSlots) {
        s = (s + 1) % maxSlots;
        tries++;
      }
      if (taken.has(s)) continue;
      taken.add(s);
      const color = p.color || "#fdecc8";
      bands.push({
        color,
        isStart: k === p.start,
        isEnd: k === p.end,
        label: p.title || p.name || p.content || "일정",
        slot: s,
        textColor: isLight(color) ? "#111" : "#fff",
      });
    }
    const more = Math.max(0, dayPlans.length - bands.length);
    return (
      <div className="cal-bands">
        {bands.map((b, i) => (
          <div
            key={i}
            className={[
              "cal-band",
              b.isStart ? "cal-band--start" : "cal-band--no-left",
              b.isEnd ? "cal-band--end" : "cal-band--no-right",
            ].join(" ")}
            style={{ background: b.color, top: `${b.slot * slotHeight}px` }}
          >
            {b.isStart && (
              <span className="cal-band__label" style={{ color: b.textColor }}>
                {b.label}
              </span>
            )}
          </div>
        ))}
        {more > 0 && <div className="cal-more">+{more} more</div>}
      </div>
    );
  };

  // 범위 클래스는 사용하지 않음 (색상 띠로 대체)
  const tileClassName = () => null;

  return (
    <div className={`plan-page ${pid ? "plan-page--project" : ""}`}>
      <div className="plan-page__top">
        {pid && (
          <button
            onClick={() => navigate(-1)}
            aria-label="뒤로가기"
            style={{
              border: "1px solid #e0e0e0",
              background: "#fff",
              borderRadius: 6,
              padding: "6px 10px",
              cursor: "pointer",
            }}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#333"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polyline points="15 18 9 12 15 6"></polyline>
              <line x1="9" y1="12" x2="21" y2="12"></line>
            </svg>
          </button>
        )}
        {pid && (
          <div className="plan-page__title">
            {(chat?.name || `프로젝트 #${pid}`)} 방의 일정
          </div>
        )}
        {!pid && (
          <PlanTab activeTab={activeTab} onChangeTab={setActiveTab} />
        )}
      </div>
      <div className="plan-page__grid">
        <div className="plan-page__left">
          <RcCalendar
            onChange={setValue}
            value={value}
            tileContent={tileContent}
            tileClassName={tileClassName}
            locale="en-US"
          />
        </div>
        <div className="plan-page__right">
          <DailyPlanList
            date={value}
            items={dayPlans}
            projectId={pid}
            participants={participants}
            myUserId={myUserId}
          />
        </div>
      </div>
    </div>
  );
};

export default PlanPage;
