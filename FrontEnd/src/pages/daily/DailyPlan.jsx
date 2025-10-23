// 각 일정 (드롭다운 포함)
import "./DailyPlan.css";

const formatRange = (start, end, time) => {
  if (time) return `${start} ${time}`;
  if (start === end) return start;
  return `${start} ~ ${end}`;
};

const DailyPlan = ({ plan }) => {
  if (!plan) return null;
  const { title, start, end, time } = plan;
  return (
    <div className="daily-plan">
      <div className="daily-plan__main">
        <div className="daily-plan__title">{title}</div>
        <div className="daily-plan__date">{formatRange(start, end, time)}</div>
      </div>
      <button className="daily-plan__menu" title="메뉴">
        ⋮
      </button>
    </div>
  );
};

export default DailyPlan;
