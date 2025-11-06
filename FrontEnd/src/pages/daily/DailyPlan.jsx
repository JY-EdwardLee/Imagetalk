// 각 일정 (드롭다운 포함)
import "./DailyPlan.css";

const formatRange = (start, end, time) => {
  if (time) return `${start} ${time}`;
  if (start === end) return start;
  return `${start} ~ ${end}`;
};

const DailyPlan = ({ plan, onClick = () => {} }) => {
  if (!plan) return null;
  const { name, start, end, time } = plan;
  const color = plan?.color || "#111";
  return (
    <div
      className="daily-plan"
      onClick={() => onClick(plan)}
      role="button"
      style={{ cursor: "pointer", "--plan-color": color }}
    >
      <div className="daily-plan__colorbar" aria-hidden="true" />
      <div className="daily-plan__main">
        <div className="daily-plan__title">{name}</div>
        <div className="daily-plan__date">{formatRange(start, end, time)}</div>
      </div>
    </div>
  );
};

export default DailyPlan;
