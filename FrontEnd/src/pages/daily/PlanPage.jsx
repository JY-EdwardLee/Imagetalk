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
import { getSchedule } from "../../apis/scheduleApi";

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
  const [activeTab, setActiveTab] = useState("mine"); // mine | channel | all (UI만 유지)
  const [value, setValue] = useState(new Date());
  const { projectId } = useParams();
  const pid = projectId ? Number(projectId) : null;
  const navigate = useNavigate();
  const chat = useChatStore((s) =>
    pid ? s.chats.find((c) => c.id === pid) : null,
  );
  const me = useUserStore((s) => s.me);
  const myUserId = me?.user_id;
  const mergeFromApi = useScheduleStore((s) => s.mergeFromApi);
  const participants = useMemo(() => {
    if (!pid) return [];
    if (chat?.type === "dm") {
      return [
        { id: myUserId, name: me?.name || "나" },
        { id: 2, name: chat?.name || "상대" },
      ];
    }
    return [
      { id: myUserId, name: me?.name || "나" },
      { id: 2, name: "이작가" },
      { id: 3, name: "박작가" },
    ];
  }, [pid, chat?.type, chat?.name, me?.name, myUserId]);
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
        const assignedOk = Array.isArray(p.assigned_to) && p.assigned_to.includes(myUserId);
        const ownerOk = p.user_id != null && Number(p.user_id) === Number(myUserId);
        return assignedOk || ownerOk;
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

  // 최초 진입/사용자 변경 시 일정 조회 후 스토어 병합
  useEffect(() => {
    const uid = Number(myUserId);
    if (!Number.isInteger(uid)) return;
    (async () => {
      try {
        const res = await getSchedule(uid);
        const list = Array.isArray(res?.schedules) ? res.schedules : [];
        mergeFromApi(list);
      } catch (e) {
        console.debug("getSchedule failed", e);
      }
    })();
  }, [myUserId, mergeFromApi]);

  // 캘린더 타일에 카운트/연속 색상 띠 렌더링
  const tileContent = ({ date, view }) => {
    if (view !== "month") return null;
    const k = fmt(date);
    const c = countsMap[k] || 0;
    const dayPlans = viewPlans.filter((p) => k >= p.start && k <= p.end);
    // 최대 3개까지만 밴드로 표시 (겹침 방지)
    const bands = dayPlans.slice(0, 3).map((p) => ({
      color: p.color || "#4184f7",
      start: p.start,
      end: p.end,
      isStart: k === p.start,
      isEnd: k === p.end,
    }));
    return (
      <>
        {c ? <span className="cal-badge">{c}</span> : null}
        {bands.length > 0 && (
          <div className="cal-bands">
            {bands.map((b, i) => (
              <div
                key={i}
                className={[
                  "cal-band",
                  b.isStart ? "cal-band--start" : "",
                  b.isEnd ? "cal-band--end" : "",
                ].join(" ")}
                style={{ background: b.color }}
              />
            ))}
          </div>
        )}
      </>
    );
  };

  // 범위 클래스는 사용하지 않음 (색상 띠로 대체)
  const tileClassName = () => null;

  return (
    <div className="plan-page">
      {pid && (
        <div style={{ padding: 12 }}>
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
        </div>
      )}
      <PlanTab activeTab={activeTab} onChangeTab={setActiveTab} />
      <div className="plan-page__grid">
        <div className="plan-page__left">
          <RcCalendar
            onChange={setValue}
            value={value}
            tileContent={tileContent}
            tileClassName={tileClassName}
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
