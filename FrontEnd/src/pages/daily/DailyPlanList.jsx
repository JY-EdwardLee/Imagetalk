// 하루 일정 리스트
import DailyPlan from "./DailyPlan";
import "./DailyPlanList.css";

const formatHeader = (date) => {
  try {
    return date.toISOString().slice(0, 10);
  } catch {
    return "";
  }
};

const DailyPlanList = ({ date, items = [] }) => {
  return (
    <div className="daily-list">
      <div className="daily-list__header">{formatHeader(date)} 일정</div>
      <div className="daily-list__items">
        {items.map((p) => (
          <DailyPlan key={p.id} plan={p} />
        ))}
      </div>
      <button className="daily-list__add">＋ 일정 추가</button>
    </div>
  );
};

export default DailyPlanList
