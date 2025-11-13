import PlanTextField from "./PlanTextField";
import { useState, useEffect } from "react";
import { useScheduleStore } from "../../store/scheduleStore";
import { getScheduleDetail } from "../../apis/scheduleApi";
import "./PlanCreateModal.css";
import "./PlanDetailModal.css";

const PlanDetailModal = ({
  isOpen = false,
  plan = null,
  onClose = () => {},
  onEdit = () => {},
  onDelete = () => {},
}) => {
  const [detailData, setDetailData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [editing, setEditing] = useState(false);
  // local edit states
  const [nameS, setNameS] = useState("");
  const [startDateS, setStartDateS] = useState("");
  const [startTimeS, setStartTimeS] = useState("");
  const [endDateS, setEndDateS] = useState("");
  const [endTimeS, setEndTimeS] = useState("");
  const [allDayS, setAllDayS] = useState(false);
  const [descriptionS, setDescriptionS] = useState("");
  const [colorS, setColorS] = useState("#de6969");
  const [attendeesS, setAttendeesS] = useState([]);
  const updateScheduleRemote = useScheduleStore((s) => s.updateScheduleRemote);
  
  // 일정 상세 정보 조회
  useEffect(() => {
    if (!isOpen || !plan) {
      setDetailData(null);
      setEditing(false);
      return;
    }
    
    const scheduleId = plan.schedule_id || plan.id;
    if (!scheduleId) {
      setDetailData(plan);
      return;
    }
    
    const fetchDetail = async () => {
      setLoading(true);
      try {
        const data = await getScheduleDetail(scheduleId);
        setDetailData(data);
      } catch (e) {
        console.debug("getScheduleDetail failed", e);
        setDetailData(plan); // 실패 시 기존 데이터 사용
      } finally {
        setLoading(false);
      }
    };
    
    fetchDetail();
  }, [isOpen, plan]);

  // sync local edit buffer when data loads or edit mode exits
  useEffect(() => {
    if (!detailData && !plan) return;
    const data = detailData || plan;
    const { name, start_date, end_date, description, attendees, color } = data;
    const fmtDate = (ds) => {
      if (!ds) return "";
      try {
        const d = new Date(ds);
        const y = d.getFullYear();
        const m = String(d.getMonth() + 1).padStart(2, "0");
        const dd = String(d.getDate()).padStart(2, "0");
        return `${y}-${m}-${dd}`;
      } catch { return ""; }
    };
    const fmtTime = (ds) => {
      if (!ds) return "";
      try {
        const d = new Date(ds);
        const h = String(d.getHours()).padStart(2, "0");
        const mm = String(d.getMinutes()).padStart(2, "0");
        return `${h}:${mm}`;
      } catch { return ""; }
    };
    const s = fmtDate(start_date);
    const e = fmtDate(end_date);
    const st = fmtTime(start_date);
    const et = fmtTime(end_date);
    const same = s && e && s === e;
    const all = same && st === "00:00" && (et === "23:59" || et === "00:00");
    setNameS(name || "");
    setStartDateS(s);
    setStartTimeS(st);
    setEndDateS(e);
    setEndTimeS(et);
    setAllDayS(!!all);
    setDescriptionS(description || "");
    setColorS(color || "#de6969");
    setAttendeesS(Array.isArray(attendees) ? attendees.map(a => a.user_id) : []);
  }, [detailData, plan]);
  
  if (!isOpen || !plan) return null;
  
  // API 데이터가 있으면 사용, 없으면 기존 plan 데이터 사용
  const currentData = detailData || plan;
  const { name, start_date, end_date, description, attendees } = currentData;
  
  // 날짜 포맷 변환 (YYYY-MM-DD)
  const formatDate = (dateString) => {
    if (!dateString) return "";
    try {
      const date = new Date(dateString);
      const y = date.getFullYear();
      const m = String(date.getMonth() + 1).padStart(2, "0");
      const d = String(date.getDate()).padStart(2, "0");
      return `${y}-${m}-${d}`;
    } catch {
      return "";
    }
  };
  
  // 시간 포맷 변환 (HH:MM)
  const formatTimeHHMM = (dateString) => {
    if (!dateString) return "";
    try {
      const date = new Date(dateString);
      const h = String(date.getHours()).padStart(2, "0");
      const m = String(date.getMinutes()).padStart(2, "0");
      return `${h}:${m}`;
    } catch {
      return "";
    }
  };
  
  const start = formatDate(start_date);
  const end = formatDate(end_date);
  const startTime = formatTimeHHMM(start_date);
  const endTime = formatTimeHHMM(end_date);
  const sameDay = start && end && start === end;
  const isAllDay = sameDay && startTime === "00:00" && (endTime === "23:59" || endTime === "00:00");
  const color = currentData.color || "#de6969";
  const label = (t) => <div className="plan-detail__label">{t}</div>;

  // Build ISO string from date+time like create/edit modals do
  const toIso = (d, t) => {
    const dateStr = d || "";
    const timeStr = t ? `${t}:00` : "00:00:00";
    return `${dateStr}T${timeStr}.000Z`;
  };

  // Validation (edit mode): prevent end earlier than start, same as create modal
  const startDT_edit = editing && startDateS
    ? new Date(`${startDateS}T${(startTimeS || "00:00")}:00`)
    : null;
  const endDT_edit = editing && endDateS
    ? new Date(`${endDateS}T${(endTimeS || "00:00")}:00`)
    : null;
  const invalidRange = editing && startDT_edit && endDT_edit
    ? endDT_edit.getTime() < startDT_edit.getTime()
    : false;

  const saveEdit = async () => {
    // originals derived from current data (for no-op and defaults)
    const origSD = start;
    const origED = end;
    const origST = startTime;
    const origET = endTime;
    const origAll = isAllDay;

    // effective values to submit: prefer edited state, else keep originals
    const sD = allDayS ? (startDateS || endDateS || origSD || origED) : (startDateS || origSD);
    const eD = allDayS ? (startDateS || endDateS || origSD || origED) : (endDateS || origED);
    const sT = allDayS ? "00:00" : (startTimeS || origST || "00:00");
    let eT;
    if (allDayS) {
      // preserve original representation (00:00 vs 23:59) if it was all-day
      if (origAll && (origET === "00:00" || origET === "23:59")) {
        eT = origET;
      } else {
        eT = "23:59";
      }
    } else {
      eT = endTimeS || origET || sT;
    }
    // simple validation
    if (!sD || !eD) {
      alert("날짜를 확인해 주세요.");
      return;
    }
    const startDT = new Date(`${sD}T${sT || "00:00"}:00`).getTime();
    const endDT = new Date(`${eD}T${eT || "00:00"}:00`).getTime();
    if (endDT < startDT) {
      alert("끝 날짜/시간이 시작보다 빠를 수 없습니다.");
      return;
    }
    try {
      const backendId = (detailData || plan)?.schedule_id ?? (detailData || plan)?.id_backend;
      if (backendId == null) throw new Error("식별자를 찾을 수 없습니다.");
      const userId = (detailData || plan)?.user_id;
      if (!Number.isInteger(Number(userId))) {
        alert("사용자 정보를 확인할 수 없습니다.");
        return;
      }
      const nextName = (nameS?.trim() ?? "") || (name || "일정");
      const nextDesc = descriptionS ?? (description || "");
      const nextColor = colorS || color || "#de6969";

      // no-op guard: if nothing changed, just exit edit mode without API call
      const noChange =
        nextName === (name || "일정") &&
        nextDesc === (description || "") &&
        nextColor === (color || "#de6969") &&
        sD === (origSD || "") &&
        eD === (origED || "") &&
        sT === (origST || "") &&
        eT === (origET || "");
      if (noChange) {
        setEditing(false);
        return;
      }

      const req = {
        name: nextName,
        description: nextDesc,
        start_date: toIso(sD, sT),
        end_date: toIso(eD, eT),
        color: nextColor,
        user_id: Number(userId),
      };
      await updateScheduleRemote(backendId, req, (detailData || plan)?.id);
      // reflect locally and exit edit mode
      setDetailData({ ...(detailData || plan), ...req });
      setEditing(false);
    } catch (e) {
      alert(e?.message || "일정 수정 실패");
    }
  };
  
  if (loading) {
    return (
      <div className="plan-create__overlay" onClick={onClose}>
        <div className="plan-create__modal" onClick={(e) => e.stopPropagation()}>
          <div className="plan-create__header">
            <div className="plan-create__title">일정 정보를 불러오는 중...</div>
          </div>
        </div>
      </div>
    );
  }
  
  return (
    <div className="plan-create__overlay" onClick={onClose}>
      <div className="plan-create__modal plan-detail" onClick={(e) => e.stopPropagation()}>
        <div className="plan-create__header">
          <div className="plan-create__title" title={name}>
            {name || "일정"}
          </div>
          <button
            className="plan-create__close"
            onClick={onClose}
            aria-label="close"
          >
            ×
          </button>
        </div>

        <div className={editing ? undefined : "plan-detail__lock"}>
          {/* 제목 + 색상: 생성 모달과 동일 레이아웃 */}
          <div className="plan-create__row">
            <input
              className="plan-create__input plan-create__input--title"
              placeholder="일정 내용을 입력하세요."
              value={editing ? nameS : (name || "")}
              onChange={editing ? (e) => setNameS(e.target.value) : undefined}
              readOnly={!editing}
            />
            <label className="plan-create__color">
              <input
                type="color"
                value={editing ? colorS : color}
                onChange={editing ? (e) => setColorS(e.target.value) : undefined}
                aria-label="color"
              />
              <span style={{ background: editing ? colorS : color }} />
            </label>
          </div>

          {/* 시작 */}
          <div className="plan-create__group">
            <div className="plan-create__label">시작</div>
            <div className="plan-create__controls plan-detail__controls">
              <input
                type="date"
                className="plan-create__input"
                value={editing ? startDateS : (start || "")}
                onChange={editing ? (e) => setStartDateS(e.target.value) : undefined}
              />
              <input
                type="time"
                className="plan-create__input"
                value={editing ? startTimeS : (startTime || "")}
                onChange={editing ? (e) => setStartTimeS(e.target.value) : undefined}
                placeholder="시간"
                disabled={editing ? allDayS : false}
              />
            </div>
          </div>

          {/* 종일 */}
          <div className="plan-create__group">
            <div className="plan-create__label">종일</div>
            <div className="plan-create__controls">
              <label className="allday-label">
                <input
                  type="checkbox"
                  checked={editing ? allDayS : !!isAllDay}
                  onChange={editing ? (e) => setAllDayS(e.target.checked) : undefined}
                />
                <span className="allday-text">하루종일</span>
              </label>
            </div>
          </div>

          {/* 끝 */}
          <div className="plan-create__group">
            <div className="plan-create__label">끝</div>
            <div className="plan-create__controls plan-detail__controls">
              <input
                type="date"
                className="plan-create__input"
                value={editing ? endDateS : (end || "")}
                onChange={editing ? (e) => setEndDateS(e.target.value) : undefined}
                min={editing ? (startDateS || undefined) : undefined}
                aria-invalid={invalidRange ? "true" : undefined}
              />
              <input
                type="time"
                className="plan-create__input"
                value={editing ? endTimeS : (endTime || "")}
                onChange={editing ? (e) => setEndTimeS(e.target.value) : undefined}
                placeholder="시간"
                min={editing && startDateS && endDateS === startDateS ? (startTimeS || undefined) : undefined}
                disabled={editing ? allDayS : false}
                aria-invalid={invalidRange ? "true" : undefined}
              />
            </div>
            {editing && invalidRange && (
              <div className="plan-create__error">끝 날짜/시간이 시작보다 빠를 수 없습니다.</div>
            )}
          </div>

          <div className="plan-create__group">
            <div className="plan-create__label">메모</div>
            <PlanTextField
              value={editing ? descriptionS : (description || "")}
              onChange={editing ? (e) => setDescriptionS(e.target.value) : undefined}
              rows={4}
            />
          </div>

          {Array.isArray(attendees) && attendees.length > 0 && (
            <div className="plan-create__group">
              <div className="plan-create__label">담당자</div>
              <div
                className="plan-create__controls"
                style={{ display: "flex", flexDirection: "column", gap: 6 }}
              >
                {attendees.map((u) => (
                  <label
                    key={u.user_id}
                    style={{ display: "flex", alignItems: "center", gap: 8 }}
                  >
                    {editing && (
                      <input
                        type="checkbox"
                        checked={attendeesS.includes(u.user_id)}
                        onChange={() =>
                          setAttendeesS((prev) =>
                            prev.includes(u.user_id)
                              ? prev.filter((id) => id !== u.user_id)
                              : [...prev, u.user_id]
                          )
                        }
                      />
                    )}
                    {u.profile_image ? (
                      <img
                        src={u.profile_image}
                        alt={u.name}
                        style={{
                          width: "24px",
                          height: "24px",
                          borderRadius: "50%",
                          objectFit: "cover",
                        }}
                      />
                    ) : (
                      <div
                        style={{
                          width: "24px",
                          height: "24px",
                          borderRadius: "50%",
                          backgroundColor: "#e5e7eb",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          fontSize: "12px",
                          color: "#6b7280",
                        }}
                      >
                        {u.name?.charAt(0) || "U"}
                      </div>
                    )}
                    <span className="plan-assignee-name">{u.name || u.nickname || "알 수 없음"}</span>
                  </label>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="plan-detail__actions">
          <button
            className={`plan-create__submit ${editing ? "plan-detail__primary" : ""}`}
            type="button"
            onClick={() => (editing ? saveEdit() : setEditing(true))}
            disabled={editing ? invalidRange : false}
          >
            {editing ? "수정 완료" : "수정하기"}
          </button>
          <button
            className="plan-create__submit plan-detail__delete"
            type="button"
            onClick={onDelete}
          >
            삭제하기
          </button>
        </div>
      </div>
    </div>
  );
};

export default PlanDetailModal;
