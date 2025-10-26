// 이미지 목록 컴포넌트
// props:
// - items: Array<{ id, project_id, dataUrl, created_at, sender_id }>
// - onClickItem?: (item) => void
// - emptyText?: string
const ImageList = ({ items = [], onClickItem = () => {}, emptyText = "보관된 이미지가 없습니다." }) => {
  if (!items?.length) {
    return (
      <div style={{ padding: 16, color: "#666", fontSize: 14 }}>{emptyText}</div>
    );
  }

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))",
        gap: 12,
        padding: 12,
      }}
    >
      {items.map((img) => (
        <button
          key={img.id}
          onClick={() => onClickItem(img)}
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
            background: "#fff",
            border: "1px solid #e0e0e0",
            borderRadius: 8,
            overflow: "hidden",
            textAlign: "left",
            cursor: "pointer",
          }}
        >
          <div
            style={{
              aspectRatio: "1 / 1",
              width: "100%",
              background: "#f5f5f5",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <img
              src={img.dataUrl}
              alt={`img-${img.id}`}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </div>
          <div style={{ padding: "8px 10px", fontSize: 12, color: "#555" }}>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span style={{ color: "#888" }}>프로젝트 #{img.project_id}</span>
              <span>{new Date(img.created_at || Date.now()).toLocaleString()}</span>
            </div>
            {img.sender_id != null && (
              <div style={{ marginTop: 4, color: "#777" }}>보낸사람: {img.sender_id}</div>
            )}
          </div>
        </button>
      ))}
    </div>
  );
};

export default ImageList;
