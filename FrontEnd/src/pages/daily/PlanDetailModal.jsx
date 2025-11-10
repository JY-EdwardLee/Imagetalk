import PlanTextField from "./PlanTextField";
import "./PlanDetailModal.css";

const PlanDetailModal = ({
  isOpen = false,
  plan = null,
  onClose = () => {},
  onEdit = () => {},
  onDelete = () => {},
}) => {
  if (!isOpen || !plan) return null;
  const { name, start, end, time, description } = plan;
  const label = (t) => <div className="plan-detail__label">{t}</div>;
  const fmtTime = (t) => {
    if (!t) return "";
    const [hh, mm] = String(t).split(":");
    const h = Number(hh);
    const ampm = h < 12 ? "AM" : "PM";
    const h12 = h % 12 === 0 ? 12 : h % 12;
    return `${ampm} ${String(h12).padStart(2, "0")}:${mm || "00"}`;
  };
  const hasTime = !!time;
  return (
    <div className="plan-create__overlay" onClick={onClose}>
      <div className="plan-create__modal" onClick={(e) => e.stopPropagation()}>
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

        <div className="plan-create__group">
          <div className="plan-create__controls plan-detail__controls">
            {label("시작")}
            <input
              className="plan-create__input"
              value={start || ""}
              readOnly
            />
            <input
              className="plan-create__input"
              value={fmtTime(time)}
              readOnly
            />
          </div>
        </div>

        <div className="plan-create__group">
          <div className="plan-create__controls plan-detail__controls">
            {label("끝")}
            <input className="plan-create__input" value={end || ""} readOnly />
            <input
              value={hasTime ? fmtTime(time) : ""}
              readOnly
              className={
                "plan-create__input " +
                (!hasTime ? "plan-detail__time--hidden" : "")
              }
            />
          </div>
        </div>

        <div className="plan-create__group">
          <div className="plan-create__label">메모</div>
          <PlanTextField
            value={description || ""}
            onChange={() => {}}
            rows={4}
          />
        </div>

        <div className="plan-detail__actions">
          <button
            className="plan-create__submit"
            type="button"
            onClick={onEdit}
          >
            수정하기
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
