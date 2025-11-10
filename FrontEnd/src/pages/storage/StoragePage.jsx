import { useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useChatStore } from "../../store/chatStore";
import { useUserStore } from "../../store/userStore";
import ImageList from "./ImageList";
import "./StoragePage.css";

const StoragePage = () => {
  const images = useChatStore((s) => s.storageImages);
  const chats = useChatStore((s) => s.chats);
  const me = useUserStore((s) => s.me);
  const { projectId } = useParams();
  const navigate = useNavigate();
  const pid = projectId ? Number(projectId) : null;
  const [query, setQuery] = useState("");
  const [topTab, setTopTab] = useState("ALL"); // ALL | MINE | BOOKMARK
  const [chatFilter, setChatFilter] = useState("all"); // all | project | dm
  const [selectedPids, setSelectedPids] = useState([]); // multi-select when not in project route

  // If route has pid, that takes precedence; otherwise use multi-selected list
  const effectivePids = useMemo(() => {
    if (pid != null) return [Number(pid)];
    const unique = Array.from(
      new Set((selectedPids || []).map(Number).filter(Number.isFinite)),
    );
    return unique;
  }, [pid, selectedPids]);

  const filtered = useMemo(() => {
    let base = images;
    if (effectivePids.length > 0) {
      const set = new Set(effectivePids.map(Number));
      base = base.filter((img) => set.has(Number(img.project_id)));
    }

    if (topTab === "MINE") {
      base = base.filter(
        (img) => Number(img.sender_id) === Number(me?.user_id),
      );
    } else if (topTab === "BOOKMARK") {
      base = base.filter((img) => img.bookmarked === true);
    }

    if (!query) return base;
    const q = query.toLowerCase();
    return base.filter(
      (img) =>
        String(img.project_id).includes(q) ||
        new Date(img.created_at || Date.now())
          .toLocaleString()
          .toLowerCase()
          .includes(q),
    );
  }, [images, query, effectivePids, topTab, me?.user_id]);

  return (
    <div className="storage-page">
      <div className="storage-header">
        {pid && (
          <button
            onClick={() => navigate(-1)}
            aria-label="뒤로가기"
            className="back-btn"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#333"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polyline points="15 18 9 12 15 6"></polyline>
              <line x1="9" y1="12" x2="21" y2="12"></line>
            </svg>
          </button>
        )}
        <h2 className="storage-title">
          {pid
            ? `${chats.find((c) => Number(c.id) === Number(pid))?.name || ""}의 `
            : ""}
          보관함
        </h2>
      </div>

      {/* search bar above filter chips (content column) */}
      <div className="storage-search">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="해시태그나 프로젝트 이름을 검색해보세요."
          className="search-input"
        />
      </div>

      <div className="storage-top-tabs">
        {[
          { key: "ALL", label: "ALL" },
          { key: "MINE", label: "내가 등록한 자료" },
          { key: "BOOKMARK", label: "북마크" },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setTopTab(t.key)}
            className={`tab-btn ${topTab === t.key ? "is-active" : ""}`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {!pid && (
        <div className="storage-chatbar">
          <button
            onClick={() => setSelectedPids([])}
            className={`chat-btn ${effectivePids.length === 0 ? "is-active" : ""}`}
          >
            전체 채팅방
          </button>
          {chats
            .filter((c) =>
              chatFilter === "all"
                ? true
                : chatFilter === "project"
                  ? c.type === "project"
                  : c.type === "dm",
            )
            .map((c) => (
              <button
                key={c.id}
                onClick={() => {
                  setSelectedPids((prev) => {
                    const idNum = Number(c.id);
                    const set = new Set(prev.map(Number));
                    if (set.has(idNum)) set.delete(idNum);
                    else set.add(idNum);
                    return Array.from(set);
                  });
                }}
                className={`chat-btn ${effectivePids.includes(Number(c.id)) ? "is-active" : ""}`}
              >
                {c.name}
              </button>
            ))}
        </div>
      )}

      <div className="storage-content">
        <ImageList items={filtered} />
      </div>
    </div>
  );
};

export default StoragePage;
