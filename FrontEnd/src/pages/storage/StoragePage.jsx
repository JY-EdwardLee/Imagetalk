import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import ImageList from "./ImageList";

const StoragePage = () => {
  const images = useChatStore((s) => s.storageImages);
  const { projectId } = useParams();
  const pid = projectId ? Number(projectId) : null;
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const base = pid ? images.filter((img) => Number(img.project_id) === pid) : images;
    if (!query) return base;
    const q = query.toLowerCase();
    // 간단한 필터: 프로젝트 ID나 날짜 문자열 포함 여부
    return base.filter((img) =>
      String(img.project_id).includes(q) ||
      new Date(img.created_at || Date.now()).toLocaleString().toLowerCase().includes(q)
    );
  }, [images, query, pid]);

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <div style={{ padding: 12, display: "flex", gap: 8, alignItems: "center" }}>
        <h2 style={{ margin: 0, fontSize: 18, fontWeight: 700 }}>
          보관함{pid ? ` · 방#${pid}` : " (전체)"}
        </h2>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="검색: 프로젝트 ID/날짜"
          style={{
            flex: 1,
            maxWidth: 360,
            border: "1px solid #ddd",
            borderRadius: 6,
            padding: "8px 10px",
          }}
        />
      </div>

      <div style={{ flex: 1, overflow: "auto" }}>
        <ImageList items={filtered} />
      </div>
    </div>
  );
};

export default StoragePage;
