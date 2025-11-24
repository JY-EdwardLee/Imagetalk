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
import { getSchedule, getProjectSchedules, getProjectMembers } from "../../apis/scheduleApi";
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
  const [activeTab, setActiveTab] = useState(pid ? "channel" : "mine");
  const [value, setValue] = useState(new Date());
  const [loading, setLoading] = useState(true);
  const [projectMembers, setProjectMembers] = useState([]);
  const [isMobile, setIsMobile] = useState(false);
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const [sheetDragStartY, setSheetDragStartY] = useState(null);
  const navigate = useNavigate();
  const chat = useChatStore((s) =>
    pid ? s.chats.find((c) => c.id === pid) : null,
  );
  const me = useUserStore((s) => s.me);
  const myUserId = me?.user_id;
  const hydrateProjects = useChatStore((s) => s.hydrateProjects);
  const mergeFromApi = useScheduleStore((s) => s.mergeFromApi);
  
  // 실제 프로젝트 멤버 데이터 사용
  const participants = useMemo(() => {
    if (!pid || !Array.isArray(projectMembers)) return [];
    
    return projectMembers.map((member) => ({
      id: member.user?.user_id,
      name: member.user?.name || "",
      nickname: member.user?.nickname || "",
      profileImage: member.user?.profile_image || null,
    }));
  }, [pid, projectMembers]);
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
      // Only personal schedules (project_id == null)
      return scopedPlans.filter((p) => p.project_id == null);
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

  // 최초 진입/사용자 변경 시 일정 조회 후 스토어 병합 (프로젝트가 아닐 때만)
  useEffect(() => {
    if (pid) return; // 프로젝트가 있으면 실행하지 않음
    
    const uid = Number(myUserId);
    if (!Number.isInteger(uid)) return;
    
    const fetchSchedules = async () => {
      setLoading(true);
      try {
        const res = await getSchedule(uid);
        const list = Array.isArray(res?.schedules) ? res.schedules : [];
        mergeFromApi(list);
      } catch (e) {
        console.debug("getSchedule failed", e);
      } finally {
        setLoading(false);
      }
    };
    
    fetchSchedules();
  }, [myUserId, mergeFromApi, pid]);
  
  // 프로젝트 변경 시 일정 새로고침
  useEffect(() => {
    if (!pid) return; // 프로젝트가 없으면 실행하지 않음
    
    const fetchProjectSchedules = async () => {
      setLoading(true);
      try {
        const res = await getProjectSchedules(pid);
        const list = Array.isArray(res?.schedules) ? res.schedules : [];
        mergeFromApi(list);
      } catch (e) {
        console.debug("getProjectSchedules failed", e);
      } finally {
        setLoading(false);
      }
    };
    
    fetchProjectSchedules();
  }, [pid, mergeFromApi]);

  // 프로젝트 멤버 조회
  useEffect(() => {
    if (!pid) return; // 프로젝트가 없으면 실행하지 않음
    
    const fetchProjectMembers = async () => {
      try {
        const res = await getProjectMembers(pid);
        const members = Array.isArray(res?.project_members) ? res.project_members : [];
        setProjectMembers(members);
      } catch (e) {
        console.debug("getProjectMembers failed", e);
        setProjectMembers([]); // 실패 시 빈 배열로 설정
      }
    };
    
    fetchProjectMembers();
  }, [pid]);

  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(max-width: 431px)");
    const handler = (e) => setIsMobile(e.matches);
    setIsMobile(mq.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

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

  // 모바일: 날짜를 탭했을 때만 바텀시트 열기
  const handleDateClick = (nextDate) => {
    setValue(nextDate);
    if (isMobile) {
      setIsSheetOpen(true);
    }
  };

  const handleSheetDragStart = (e) => {
    const touch = e.touches?.[0];
    const clientY = touch?.clientY ?? e.clientY;
    if (typeof clientY === "number") {
      setSheetDragStartY(clientY);
    }
  };

  const handleSheetDragEnd = (e) => {
    if (sheetDragStartY == null) return;
    const touch = e.changedTouches?.[0];
    const clientY = touch?.clientY ?? e.clientY;
    if (typeof clientY === "number") {
      const delta = clientY - sheetDragStartY;
      if (delta > 40) {
        setIsSheetOpen(false);
      }
    }
    setSheetDragStartY(null);
  };

  // 프로젝트 / 경로가 바뀔 때마다(전역/채널 이동) 모바일 바텀시트는 항상 닫힌 상태에서 시작
  useEffect(() => {
    if (isMobile) {
      setIsSheetOpen(false);
    }
  }, [pid, isMobile]);

  return (
    <div className={`plan-page ${pid ? "plan-page--project" : ""}`}>
      <div className="plan-page__top">
        {pid && (
          <button
            onClick={() => navigate(-1)}
            aria-label="뒤로가기"
            style={{
              border: "0.0625rem solid #e0e0e0",
              background: "#fff",
              borderRadius: 6,
              padding: "0.375rem 0.625rem",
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
      </div>
      <div className="plan-page__grid">
        <div className="plan-page__left">
          {!pid && (
            <div className="plan-page__tabs">
              <PlanTab
                activeTab={activeTab}
                onChangeTab={setActiveTab}
                projectId={pid}
              />
            </div>
          )}
          <RcCalendar
            onChange={setValue}
            onClickDay={handleDateClick}
            value={value}
            tileContent={tileContent}
            tileClassName={tileClassName}
            locale="en-US"
          />
        </div>
        <div
          className={`plan-page__right ${
            isMobile ? "plan-page__right--sheet" : ""
          } ${isMobile && isSheetOpen ? "plan-page__right--sheet-open" : ""}`}
        >
          {isMobile && (
            <div
              className="plan-sheet__handle"
              onTouchStart={handleSheetDragStart}
              onTouchEnd={handleSheetDragEnd}
              onMouseDown={handleSheetDragStart}
              onMouseUp={handleSheetDragEnd}
              onClick={() => setIsSheetOpen(false)}
            >
              <div className="plan-sheet__handle-bar" />
            </div>
          )}
          <DailyPlanList
            date={value}
            items={dayPlans}
            projectId={pid}
            participants={participants}
            myUserId={myUserId}
            projectName={chat?.name || (pid ? `프로젝트 #${pid}` : undefined)}
          />
        </div>
      </div>
    </div>
  );
};

export default PlanPage;
