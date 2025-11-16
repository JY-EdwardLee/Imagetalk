// 일정 생성 모달
import { useState, useEffect } from "react";
import "./PlanCreateModal.css";
import PlanTextField from "./PlanTextField";

const PlanCreateModal = ({
  isOpen = false,
  onClose = () => {},
  onSubmit = () => {},
  participants = [],
  myUserId = 1,
  initial = null,
  submitLabel = "일정 생성",
  projectId,
}) => {
  const [name, setName] = useState("");
  const [startDate, setStartDate] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endDate, setEndDate] = useState("");
  const [endTime, setEndTime] = useState("");
  const [description, setDescription] = useState("");
  const [colorTemp, setColorTemp] = useState("#de6969");
  const [allDay, setAllDay] = useState(false);
  const [assignees, setAssignees] = useState(() =>
    myUserId != null ? [myUserId] : [],
  );

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isOpen, onClose]);

  useEffect(() => {
    if (!isOpen) return;
    if (!initial) return;
    setName(initial.name || initial.title || "");
    setStartDate(initial.start || "");
    setStartTime(initial.time || "");
    setEndDate(initial.end || initial.start || "");
    setEndTime("");
    setDescription(
      initial.description != null ? initial.description : initial.memo || "",
    );
    setColorTemp(initial.color || "#de6969");
    setAllDay(!initial.time);
    if (Array.isArray(initial.assigned_to)) {
      setAssignees(initial.assigned_to);
    } else if (myUserId != null && !projectId) {
      // 프로젝트가 아닌 개인 일정에만 기본 담당자 설정
      setAssignees([myUserId]);
    } else {
      // 프로젝트 일정은 기본 담당자 없이 시작
      setAssignees([]);
    }
  }, [isOpen, initial, myUserId, projectId]);

  // Keep end date/time synced when all-day is enabled
  useEffect(() => {
    if (!allDay) return;
    const todayStr = new Date().toISOString().slice(0, 10);
    const base = startDate || endDate || todayStr;
    if (!startDate) setStartDate(base);
    setStartTime("00:00");
    setEndDate(base);
    // HTML time input doesn't accept 24:00; use 23:59
    setEndTime("23:59");
  }, [allDay, startDate, endDate]);

  const startDT = startDate
    ? new Date(`${startDate}T${startTime || "00:00"}:00`)
    : null;
  const endDT = endDate
    ? new Date(`${endDate}T${endTime || "00:00"}:00`)
    : null;
  const invalidRange = startDT && endDT ? endDT.getTime() < startDT.getTime() : false;

  if (!isOpen) return null;

  const toggleAssignee = (uid) => {
    setAssignees((prev) =>
      prev.includes(uid) ? prev.filter((v) => v !== uid) : [...prev, uid],
    );
  };

  const submit = () => {
    if (invalidRange) return;
    onSubmit({
      project_id: projectId ?? initial?.project_id ?? null,
      name,
      startDate,
      startTime,
      endDate,
      endTime,
      description,
      color: colorTemp,
      attendees: assignees, // 담당자 정보를 attendees 배열로 전송
    });
    onClose();
  };

  return (
    <div className="plan-create__overlay" onClick={onClose}>
      <div className="plan-create__modal" onClick={(e) => e.stopPropagation()}>
        <div className="plan-create__header">
          <div className="plan-create__title">일정 추가</div>
          <button
            className="plan-create__close"
            onClick={onClose}
            aria-label="close"
          >
            ×
          </button>
        </div>

        <div className="plan-create__row">
          <input
            className="plan-create__input plan-create__input--title"
            placeholder="일정 내용을 입력하세요."
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <label className="plan-create__color">
            <input
              type="color"
              value={colorTemp}
              onChange={(e) => setColorTemp(e.target.value)}
              aria-label="color"
            />
            <span style={{ background: colorTemp }} />
          </label>
        </div>

        <div className="plan-create__group">
          <div className="plan-create__label">시작</div>
          <div className="plan-create__controls">
            <input
              type="date"
              className="plan-create__input"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
            <input
              type="time"
              className="plan-create__input"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              disabled={allDay}
            />
          </div>
        </div>

        <div className="plan-create__group">
          <div className="plan-create__label">종일</div>
          <div className="plan-create__controls">
            <label className="allday-label">
              <input
                type="checkbox"
                checked={allDay}
                onChange={(e) => setAllDay(e.target.checked)}
              />
              <span className="allday-text">하루종일</span>
            </label>
          </div>
        </div>

        <div className="plan-create__group">
          <div className="plan-create__label">끝</div>
          <div className="plan-create__controls">
            <input
              type="date"
              className="plan-create__input"
              value={endDate}
              min={startDate || undefined}
              onChange={(e) => setEndDate(e.target.value)}
              aria-invalid={invalidRange ? "true" : undefined}
            />
            <input
              type="time"
              className="plan-create__input"
              value={endTime}
              min={startDate && endDate === startDate ? (startTime || undefined) : undefined}
              onChange={(e) => setEndTime(e.target.value)}
              disabled={allDay}
              aria-invalid={invalidRange ? "true" : undefined}
            />
          </div>
          {invalidRange && (
            <div className="plan-create__error">끝 날짜/시간이 시작보다 빠를 수 없습니다.</div>
          )}
        </div>

        <div className="plan-create__group">
          <div className="plan-create__label">메모</div>
          <PlanTextField
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="메모를 남겨보세요."
            rows={4}
          />
        </div>

        {projectId && participants.length > 1 && (
          <div className="plan-create__group">
            <div className="plan-create__label">담당자</div>
            <div
              className="plan-create__controls"
              style={{ display: "flex", flexDirection: "column", gap: 6 }}
            >
              {participants.map((u) => (
                <label
                  key={u.id}
                  style={{ display: "flex", alignItems: "center", gap: 8 }}
                >
                  <input
                    type="checkbox"
                    checked={assignees.includes(u.id)}
                    onChange={() => toggleAssignee(u.id)}
                  />
                  {u.profileImage ? (
                    <img
                      src={u.profileImage}
                      alt={u.nickname || u.name || ""}
                      style={{
                        width: "1.5rem",
                        height: "1.5rem",
                        borderRadius: "50%",
                        objectFit: "cover"
                      }}
                    />
                  ) : (
                    <div
                      style={{
                        width: "1.5rem",
                        height: "1.5rem",
                        borderRadius: "50%",
                        backgroundColor: "#e5e7eb",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: "0.75rem",
                        color: "#6b7280"
                      }}
                    >
                      {(u.nickname || u.name || "U").charAt(0)}
                    </div>
                  )}
                  <span className="plan-assignee-name">{u.nickname || u.name || ""}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        <button className="plan-create__submit" onClick={submit} type="button" disabled={invalidRange}>
          {submitLabel}
        </button>
      </div>
    </div>
  );
};

export default PlanCreateModal;
