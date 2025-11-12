import PlanTextField from "./PlanTextField";
import { useState, useEffect } from "react";
import { getScheduleDetail } from "../../apis/scheduleApi";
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
  
  // 일정 상세 정보 조회
  useEffect(() => {
    if (!isOpen || !plan) {
      setDetailData(null);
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
  
  if (!isOpen || !plan) return null;
  
  // API 데이터가 있으면 사용, 없으면 기존 plan 데이터 사용
  const currentData = detailData || plan;
  const { name, start_date, end_date, description, attendees } = currentData;
  
  // 날짜 포맷 변환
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
  
  // 시간 포맷 변환
  const formatTime = (dateString) => {
    if (!dateString) return "";
    try {
      const date = new Date(dateString);
      const h = date.getHours();
      const m = date.getMinutes();
      const ampm = h < 12 ? "AM" : "PM";
      const h12 = h % 12 === 0 ? 12 : h % 12;
      return `${ampm} ${String(h12).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
    } catch {
      return "";
    }
  };
  
  const start = formatDate(start_date);
  const end = formatDate(end_date);
  const startTime = formatTime(start_date);
  const endTime = formatTime(end_date);
  const label = (t) => <div className="plan-detail__label">{t}</div>;
  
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
              value={startTime || ""}
              readOnly
              placeholder="시간"
            />
          </div>
        </div>

        <div className="plan-create__group">
          <div className="plan-create__controls plan-detail__controls">
            {label("끝")}
            <input className="plan-create__input" value={end || ""} readOnly />
            <input
              className="plan-create__input"
              value={endTime || ""}
              readOnly
              placeholder="시간"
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

        {Array.isArray(attendees) && attendees.length > 0 && (
          <div className="plan-create__group">
            <div className="plan-create__label">담당자</div>
            <div className="plan-detail__assignees">
              {attendees.map((attendee) => {
                return (
                  <div key={attendee.user_id} className="plan-detail__assignee">
                    {attendee.profile_image ? (
                      <img
                        src={attendee.profile_image}
                        alt={attendee.name}
                        className="plan-detail__assignee-image"
                      />
                    ) : (
                      <div className="plan-detail__assignee-avatar">
                        {attendee.name?.charAt(0) || "U"}
                      </div>
                    )}
                    <span className="plan-detail__assignee-name">
                      {attendee.name || attendee.nickname || "알 수 없음"}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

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
