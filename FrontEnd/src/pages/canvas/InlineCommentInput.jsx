import React, { useState, useRef, useEffect } from "react";

export default function InlineCommentInput({ position, onSubmit, onCancel }) {
  const [text, setText] = useState("");
  const inputRef = useRef(null);

  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.focus();
    }
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (text.trim()) {
      onSubmit(text.trim());
      setText("");
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    } else if (e.key === "Escape") {
      onCancel();
    }
  };

  return (
    <div
      style={{
        position: "fixed",
        left: Math.max(10, Math.min(position.x, window.innerWidth - 330)),
        top: Math.max(10, Math.min(position.y, window.innerHeight - 60)),
        zIndex: 2000,
        maxWidth: "calc(100vw - 20px)",
      }}
      onClick={(e) => e.stopPropagation()}
    >
      <form
        onSubmit={handleSubmit}
        style={{ display: "flex", gap: 4, flexWrap: "wrap" }}
      >
        <input
          ref={inputRef}
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="댓글을 입력하세요..."
          style={{
            flex: "1 1 auto",
            minWidth: 150,
            maxWidth: 250,
            padding: "8px 12px",
            border: "2px solid #3b82f6",
            borderRadius: 8,
            fontSize: 13,
            outline: "none",
            backgroundColor: "#fff",
            boxShadow: "0 4px 12px rgba(0,0,0,0.15)",
            boxSizing: "border-box",
          }}
        />
        <button
          type="submit"
          disabled={!text.trim()}
          style={{
            padding: "8px 16px",
            border: "none",
            borderRadius: 8,
            fontSize: 13,
            fontWeight: 500,
            backgroundColor: text.trim() ? "#3b82f6" : "#e5e7eb",
            color: text.trim() ? "#fff" : "#9ca3af",
            cursor: text.trim() ? "pointer" : "not-allowed",
            boxShadow: "0 2px 4px rgba(0,0,0,0.1)",
            whiteSpace: "nowrap",
          }}
        >
          등록
        </button>
        <button
          type="button"
          onClick={onCancel}
          style={{
            padding: "8px 12px",
            border: "none",
            borderRadius: 8,
            fontSize: 13,
            fontWeight: 500,
            backgroundColor: "#f3f4f6",
            color: "#6b7280",
            cursor: "pointer",
            boxShadow: "0 2px 4px rgba(0,0,0,0.1)",
            whiteSpace: "nowrap",
          }}
        >
          취소
        </button>
      </form>
    </div>
  );
}
