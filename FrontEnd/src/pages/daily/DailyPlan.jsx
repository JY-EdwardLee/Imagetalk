// 각 일정 (드롭다운 포함)
import "./DailyPlan.css";

const formatRange = (start, end, time) => {
  if (time) return `${start} ${time}`;
  if (start === end) return start;
  return `${start} ~ ${end}`;
};

const DailyPlan = ({ plan, onClick = () => {} }) => {
  if (!plan) return null;
  const { title, start, end, time } = plan;
  return (
    <div
      className="daily-plan"
      onClick={() => onClick(plan)}
      role="button"
      style={{ cursor: "pointer" }}
    >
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
