// 하루 일정 리스트
import { useState } from "react";
import { useChatStore } from "../../store/chatStore";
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

const DailyPlanList = ({ date, items = [], projectId = null }) => {
  const [open, setOpen] = useState(false);
  const addPlan = useChatStore((s) => s.addPlan);

  const handleSubmit = ({ title, startDate, startTime, endDate /* memo, color */ }) => {
    // 기본값 처리: 날짜가 비어 있으면 현재 선택된 date를 사용
    const fmt = (d) => (d instanceof Date ? d.toISOString().slice(0, 10) : d || "");
    const start = startDate || fmt(date);
    const end = endDate || start;
    const payload = {
      title: title?.trim() || "새 일정",
      start,
      end,
      time: startTime || undefined,
      project_id: projectId ?? null,
    };
    addPlan(payload);
    setOpen(false);
  };

  return (
    <div className="daily-list">
      <div className="daily-list__header">{formatHeader(date)} 일정</div>
      <div className="daily-list__items">
        {items.map((p) => (
          <DailyPlan key={p.id} plan={p} />
        ))}
      </div>
      <PlanAddButton onClick={() => setOpen(true)} />
      {open && (
        <PlanCreateModal
          isOpen={open}
          onClose={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      )}
    </div>
  );
};

export default DailyPlanList;
