// 일정 페이지
import { useMemo, useState } from "react";
import RcCalendar from "../../components/Calendar"; // react-calendar 래퍼 import
import DailyPlanList from "./DailyPlanList";
import PlanTab from "./PlanTab";
import "./PlanPage.css";

// 하드코딩 일정들 (기간 표시)
const mockPlans = [
  {
    id: 1,
    title: "싸피1 프로젝트 피드백 수정 제출",
    start: "2025-10-15",
    end: "2025-10-18",
  },
  { id: 2, title: "최종 수정", start: "2025-10-15", end: "2025-10-16" },
  { id: 3, title: "디자인 목업", start: "2025-10-16", end: "2025-10-17" },
  {
    id: 4,
    title: "기획 회의",
    start: "2025-10-16",
    end: "2025-10-16",
    time: "18:00",
  },
  {
    id: 5,
    title: "기획 회의2",
    start: "2025-10-16",
    end: "2025-10-16",
    time: "21:00",
  },
];

const fmt = (d) => d.toISOString().slice(0, 10);

const PlanPage = () => {
  const [activeTab, setActiveTab] = useState("mine"); // mine | channel | all
  const [value, setValue] = useState(new Date("2025-10-16T00:00:00"));

  // 날짜별 카운트 계산
  const countsMap = useMemo(() => {
    const map = {};
    for (const p of mockPlans) {
      const start = new Date(p.start);
      const end = new Date(p.end);
      for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
        const k = fmt(d);
        map[k] = (map[k] || 0) + 1;
      }
    }
    return map;
  }, []);

  // 특정 날짜에 해당하는 일정 목록
  const dayPlans = useMemo(() => {
    const key = fmt(value);
    return mockPlans.filter((p) => key >= p.start && key <= p.end);
  }, [value]);

  // 캘린더 타일에 카운트 뱃지 추가
  const tileContent = ({ date, view }) => {
    if (view !== "month") return null;
    const k = fmt(date);
    const c = countsMap[k] || 0;
    return c ? <span className="cal-badge">{c}</span> : null;
  };

  // 기간 하이라이트 클래스 부여
  const tileClassName = ({ date, view }) => {
    if (view !== "month") return null;
    const k = fmt(date);
    const inAnyRange = mockPlans.some((p) => k >= p.start && k <= p.end);
    if (!inAnyRange) return null;
    // 양끝 여부로 좌/우 라운드 표현
    const left = mockPlans.some((p) => k === p.start);
    const right = mockPlans.some((p) => k === p.end);
    return [
      "cal-range",
      left ? "cal-range--start" : "",
      right ? "cal-range--end" : "",
    ].join(" ");
  };

  return (
    <div className="plan-page">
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
          <DailyPlanList date={value} items={dayPlans} />
        </div>
      </div>
    </div>
  );
};

export default PlanPage;
