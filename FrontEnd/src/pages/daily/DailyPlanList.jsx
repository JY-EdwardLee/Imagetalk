// 하루 일정 리스트
import { useState } from "react";
import { useChatStore } from "../../store/chatStore";
import DailyPlan from "./DailyPlan";
import PlanAddButton from "./PlanAddButton";
import PlanCreateModal from "./PlanCreateModal";
import PlanDetailModal from "./PlanDetailModal";
import "./DailyPlanList.css";
import { createSchedule } from "../../apis/scheduleApi";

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
  const [detailOpen, setDetailOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const addPlan = useChatStore((s) => s.addPlan);
  const updatePlan = useChatStore((s) => s.updatePlan);
  const removePlan = useChatStore((s) => s.removePlan);

  const handleSubmit = async ({
    name,
    startDate,
    startTime,
    endDate,
    endTime,
    assigned_to,
    description,
    color,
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
      name: name?.trim() || "새 일정",
      start,
      end,
      time: startTime || undefined,
      description: description || "",
      color: color || undefined,
      project_id: projectId ?? null,
      assigned_to: Array.isArray(assigned_to)
        ? assigned_to
        : myUserId
          ? [myUserId]
          : undefined,
    };
    try {
      const toIso = (d, t) => {
        const iso = new Date(`${d}${t ? `T${t}` : "T00:00:00"}`).toISOString();
        return iso;
      };
      const req = {
        name: payload.name,
        description: payload.description,
        start_date: toIso(start, startTime),
        end_date: toIso(end, endTime || startTime),
        color: payload.color || '#de6969',
        user_id: Array.isArray(payload.assigned_to) && payload.assigned_to.length
          ? payload.assigned_to[0]
          : myUserId,
      };
      if (projectId) req.project_id = projectId;
      await createSchedule(req);
      addPlan(payload);
      setOpen(false);
    } catch (e) {
      alert(e?.message || "일정 생성 실패");
      // 실패 시에는 로컬에 추가하지 않고 모달을 유지하여 재시도 가능하게 둡니다.
    }
  };

  const handleEditSubmit = ({
    id,
    name,
    startDate,
    startTime,
    endDate,
    assigned_to,
    description,
    color,
  }) => {
    if (!id && !selected) return;
    const fmt = (d) =>
      d instanceof Date
        ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
        : d || "";
    const start = startDate || selected?.start || fmt(date);
    const end = endDate || start;
    updatePlan(id || selected.id, {
      name: name?.trim() || selected?.name || "일정",
      start,
      end,
      time: startTime ?? selected?.time,
      description: description ?? selected?.description,
      color: color ?? selected?.color,
      assigned_to: Array.isArray(assigned_to)
        ? assigned_to
        : selected?.assigned_to,
    });
    setEditOpen(false);
    setDetailOpen(false);
  };

  return (
    <div className="daily-list">
      <div className="daily-list__header">{formatHeader(date)} 일정</div>
      <div className="daily-list__items">
        {items.map((p) => (
          <DailyPlan
            key={p.id}
            plan={p}
            onClick={(pl) => {
              setSelected(pl);
              setDetailOpen(true);
            }}
          />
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
          projectId={projectId}
        />
      )}
      {detailOpen && (
        <PlanDetailModal
          isOpen={detailOpen}
          plan={selected}
          onClose={() => setDetailOpen(false)}
          onEdit={() => setEditOpen(true)}
          onDelete={() => {
            if (selected) {
              const ok = window.confirm(`'${selected.title || "일정"}'을 삭제할까요?`);
              if (ok) {
                removePlan(selected.id);
                setDetailOpen(false);
              }
            }
          }}
        />
      )}
      {editOpen && selected && (
        <PlanCreateModal
          isOpen={editOpen}
          onClose={() => setEditOpen(false)}
          onSubmit={handleEditSubmit}
          participants={participants}
          myUserId={myUserId}
          initial={selected}
          submitLabel="수정하기"
          projectId={projectId}
        />
      )}
    </div>
  );
};

export default DailyPlanList;
