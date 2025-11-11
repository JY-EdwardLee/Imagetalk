// 일정 생성 모달
import { useState, useEffect } from "react";
import "./PlanCreateModal.css";
import PlanTextField from "./PlanTextField";
import { useChatStore } from "../../store/chatStore";
import totalGetApi from "../../apis/totalGetApi";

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
  const [localParticipants, setLocalParticipants] = useState(participants);

  // 모달 열릴 때 항상 프로젝트 참여자 새로 고침: chatStore 우선, 이후 백엔드로 보강
  useEffect(() => {
    if (!isOpen) return;
    if (!projectId) return;
    (async () => {
      try {
        const chat = useChatStore.getState().chats.find(c => Number(c.id) === Number(projectId));
        if (chat?.participants?.length > 0) {
          setLocalParticipants(chat.participants.map(p => ({ id: p.user_id, name: p.nickname || p.name || "알 수 없음" })));
        } else if (participants.length > 0) {
          setLocalParticipants(participants);
        } else {
          setLocalParticipants([]);
        }
        // 백엔드에서 최신 멤버 닉네임으로 보강
        const res = await totalGetApi.project.getProjectMembers(projectId);
        const members =
          res?.members ||
          res?.data?.members ||
          res?.data?.project_members ||
          res?.project_members ||
          res?.data ||
          [];
        const mapped = Array.isArray(members)
          ? members.map(m => ({
              id: m.user_id ?? m.id ?? m.user?.user_id,
              name:
                m.nickname ??
                m.name ??
                m.user?.nickname ??
                m.user?.name ??
                "알 수 없음",
            }))
          : [];
        if (mapped.length > 0) {
          setLocalParticipants(mapped);
        }
      } catch (e) {
        console.warn("[PlanCreateModal] Failed to load participants for project", projectId, e);
      }
    })();
  }, [isOpen, projectId, participants]);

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
    } else if (myUserId != null) {
      setAssignees([myUserId]);
    }
  }, [isOpen, initial, myUserId]);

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

  if (!isOpen) return null;

  const toggleAssignee = (uid) => {
    setAssignees((prev) =>
      prev.includes(uid) ? prev.filter((v) => v !== uid) : [...prev, uid],
    );
  };

  const submit = () => {
    onSubmit({
      project_id: projectId ?? initial?.project_id ?? null,
      name,
      startDate,
      startTime,
      endDate,
      endTime,
      description,
      color: colorTemp,
      assigned_to: assignees,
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
            <label>
              <input
                type="checkbox"
                checked={allDay}
                onChange={(e) => setAllDay(e.target.checked)}
              />
              &nbsp;하루종일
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
              onChange={(e) => setEndDate(e.target.value)}
            />
            <input
              type="time"
              className="plan-create__input"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              disabled={allDay}
            />
          </div>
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

        {projectId && localParticipants.length > 0 && (
          <div className="plan-create__group">
            <div className="plan-create__label">담당자</div>
            <div
              className="plan-create__controls"
              style={{ display: "flex", flexDirection: "column", gap: 6 }}
            >
              {localParticipants.map((u) => (
                <label
                  key={u.id}
                  style={{ display: "flex", alignItems: "center", gap: 6 }}
                >
                  <input
                    type="checkbox"
                    checked={assignees.includes(u.id)}
                    onChange={() => toggleAssignee(u.id)}
                  />
                  <span>{u.name}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        <button className="plan-create__submit" onClick={submit} type="button">
          {submitLabel}
        </button>
      </div>
    </div>
  );
};

export default PlanCreateModal;
