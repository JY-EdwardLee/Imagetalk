// 일정 페이지
import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import RcCalendar from "../../components/Calendar"; // react-calendar 래퍼 import
import DailyPlanList from "./DailyPlanList";
import PlanTab from "./PlanTab";
import { useChatStore } from "../../store/chatStore";
import "./PlanPage.css";

const fmt = (d) => d.toISOString().slice(0, 10);

const PlanPage = () => {
  const [activeTab, setActiveTab] = useState("mine"); // mine | channel | all (UI만 유지)
  const [value, setValue] = useState(new Date());
  const { projectId } = useParams();
  const pid = projectId ? Number(projectId) : null;
  // 전역 plans에서 방별로 스코프
  const plans = useChatStore((s) => s.plans);
  const scopedPlans = useMemo(() => {
    if (!pid) return plans; // 글로벌 경로(/daily): 전체 표시
    // 방 경로(/chat/:projectId/daily): 해당 방의 일정만 표시 (전역 일정 제외)
    return plans.filter((p) => Number(p.project_id) === pid);
  }, [plans, pid]);

  // 날짜별 카운트 계산
  const countsMap = useMemo(() => {
    const map = {};
    for (const p of scopedPlans) {
      const start = new Date(p.start);
      const end = new Date(p.end);
      for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
        const k = fmt(d);
        map[k] = (map[k] || 0) + 1;
      }
    }
    return map;
  }, [scopedPlans]);

  // 특정 날짜에 해당하는 일정 목록
  const dayPlans = useMemo(() => {
    const key = fmt(value);
    return scopedPlans.filter((p) => key >= p.start && key <= p.end);
  }, [value, scopedPlans]);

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
    const inAnyRange = scopedPlans.some((p) => k >= p.start && k <= p.end);
    if (!inAnyRange) return null;
    // 양끝 여부로 좌/우 라운드 표현
    const left = scopedPlans.some((p) => k === p.start);
    const right = scopedPlans.some((p) => k === p.end);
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
