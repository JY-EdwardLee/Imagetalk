// 서랍, 일정, 사람 목록 있는 곳
const MenuList = ({ onClose = () => {} }) => {
  const itemStyle = { padding: "10px 12px", cursor: "pointer" };
  return (
    <div
      style={{
        background: "#fff",
        border: "1px solid #ddd",
        borderRadius: 8,
        minWidth: 180,
        boxShadow: "0 8px 24px rgba(0,0,0,0.12)",
      }}
    >
      <div style={{ ...itemStyle, fontWeight: 700 }}>메뉴</div>
      <div style={itemStyle} onClick={onClose}>
        닫기
      </div>
      <div style={{ height: 1, background: "#eee" }} />
      <div style={itemStyle}>참여자 목록</div>
      <div style={itemStyle}>파일 서랍</div>
      <div style={itemStyle}>일정</div>
      <div style={itemStyle}>채팅방 설정</div>
    </div>
  );
};

export default MenuList;
