// 하루 일정 리스트
import { useState } from "react";
import DailyPlan from "./DailyPlan";
import PlanAddButton from "./PlanAddButton";
import PlanCreateModal from "./PlanCreateModal";
import "./DailyPlanList.css";

const formatHeader = (date) => {
  try {
    return date.toISOString().slice(0, 10);
  } catch {
    return "";
  }
};

const DailyPlanList = ({ date, items = [] }) => {
  const [open, setOpen] = useState(false);

  return (
    <div className="daily-list">
      <div className="daily-list__header">{formatHeader(date)} 일정</div>
      <div className="daily-list__items">
        {items.map((p) => (
          <DailyPlan key={p.id} plan={p} />
        ))}
      </div>
      <PlanAddButton onClick={() => setOpen(true)} />
      {open && <PlanCreateModal isOpen={open} onClose={() => setOpen(false)} />}
    </div>
  );
};

export default DailyPlanList;
