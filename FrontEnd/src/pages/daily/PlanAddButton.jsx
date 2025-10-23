// 일정 추가 버튼
const PlanAddButton = ({ onClick, children }) => {
  return (
    <button className="daily-list__add" onClick={onClick} type="button">
      {children || "＋ 일정 추가"}
    </button>
  );
};

export default PlanAddButton;
