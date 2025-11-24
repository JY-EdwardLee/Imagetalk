// 일정 추가 버튼
const PlanAddButton = ({ onClick, children }) => {
  return (
    <button className="daily-list__add" onClick={onClick} type="button">
      <span className="daily-list__add-icon">+</span>
      <span className="daily-list__add-label">{children || "일정 추가"}</span>
    </button>
  );
};

export default PlanAddButton;
