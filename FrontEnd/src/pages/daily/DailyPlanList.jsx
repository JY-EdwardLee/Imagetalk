// 하루 일정 리스트
import { useState } from "react";
import { useChatStore } from "../../store/chatStore";
import DailyPlan from "./DailyPlan";
import PlanAddButton from "./PlanAddButton";
import PlanCreateModal from "./PlanCreateModal";
import "./DailyPlanList.css";

const formatHeader = (date) => {
  try {
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, "0");
    const d = String(date.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  } catch {
    return "";
  }
};

const DailyPlanList = ({
  date,
  items = [],
  projectId = null,
  participants = [],
  myUserId = 1,
}) => {
  const [open, setOpen] = useState(false);
  const addPlan = useChatStore((s) => s.addPlan);

  const handleSubmit = ({
    title,
    startDate,
    startTime,
    endDate,
    assigned_to /* memo, color */,
  }) => {
    // 기본값 처리: 날짜가 비어 있으면 현재 선택된 date를 사용
    const fmt = (d) => {
      if (!(d instanceof Date)) return d || "";
      const y = d.getFullYear();
      const m = String(d.getMonth() + 1).padStart(2, "0");
      const dd = String(d.getDate()).padStart(2, "0");
      return `${y}-${m}-${dd}`;
    };
    const start = startDate || fmt(date);
    const end = endDate || start;
    const payload = {
      title: title?.trim() || "새 일정",
      start,
      end,
      time: startTime || undefined,
      project_id: projectId ?? null,
      assigned_to: Array.isArray(assigned_to)
        ? assigned_to
        : myUserId
          ? [myUserId]
          : undefined,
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
          participants={participants}
          myUserId={myUserId}
        />
      )}
    </div>
  );
};

export default DailyPlanList;
