// 일정 메모/텍스트 입력 공용 필드
const PlanTextField = ({ value, onChange, placeholder, rows = 4 }) => {
  return (
    <textarea
      className="plan-create__textarea"
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      rows={rows}
    />
  );
};

export default PlanTextField;
