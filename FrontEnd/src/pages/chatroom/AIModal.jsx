import ChatBubbleAI from "./ChatBubbleAI";

const AIModal = ({
  aiOpen,
  aiLoading,
  aiError,
  aiMessages,
  aiSelected,
  myUserId,
  profiles,
  friends,
  onToggleSelectMsg,
  onClose,
  onSubmit,
  onOpenImage,
}) => {
  return (
    aiOpen && (
      <div
        style={{
          position: "fixed",
          inset: 0,
          background: "rgba(0,0,0,0.35)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 2100,
        }}
        onClick={() => !aiLoading && onClose()}
      >
        <div
          style={{
            width: "min(720px, 92vw)",
            height: "min(80vh, 600px)",
            background: "#fff",
            borderRadius: 12,
            boxShadow: "0 12px 40px rgba(0,0,0,0.25)",
            overflow: "hidden",
            display: "flex",
            flexDirection: "column",
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {/* AI 모달 헤더 (채팅방 헤더 스타일 복사) */}
          <div
            style={{
              position: "relative",
              display: "flex",
              alignItems: "center",
              justifyContent: "flex-start",
              gap: 12,
              padding: "10px 16px",
              background: "#fff",
              borderBottom: "1px solid #eee",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                minWidth: 0,
              }}
            >
              <div
                style={{
                  width: 36,
                  height: 36,
                  borderRadius: "50%",
                  overflow: "hidden",
                  background: "#4f46e5",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "#fff",
                  fontWeight: 700,
                  fontSize: 16,
                }}
              >
                AI
              </div>
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  minWidth: 0,
                }}
              >
                <div
                  style={{
                    fontWeight: 700,
                    fontSize: 14,
                    color: "#111",
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  AI 일정 생성
                </div>
                <div
                  style={{
                    fontSize: 11,
                    color: "#6b7280",
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  대화에서 일정 관련 메시지를 선택해 전송하세요.
                </div>
              </div>
            </div>
          </div>

          {/* AI 모달 본문 (채팅방 본문 스타일 복사) */}
          <div
            style={{
              flex: 1,
              background: "#ffffff",
              overflowY: "auto",
              padding: "18px 20px",
            }}
          >
            {aiLoading ? (
              <div style={{ padding: 24, textAlign: "center" }}>불러오는 중…</div>
            ) : aiError ? (
              <div style={{ padding: 24, color: "#d00", textAlign: "center" }}>
                {aiError}
              </div>
            ) : aiMessages.length === 0 ? (
              <div style={{ padding: 24, textAlign: "center" }}>메시지가 없습니다.</div>
            ) : (
              <>
                {/* 날짜 구분선 */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    margin: "14px 0",
                    color: "#999",
                  }}
                >
                  <div
                    style={{
                      flex: 1,
                      height: "1px",
                      background: "rgba(0, 0, 0, 0.08)",
                    }}
                  />
                  <span
                    style={{
                      margin: "0 10px",
                      fontSize: 12,
                      color: "#777",
                      background: "rgba(255, 255, 255, 0.8)",
                      padding: "2px 10px",
                      borderRadius: "999px",
                      border: "1px solid rgba(0, 0, 0, 0.06)",
                    }}
                  >
                    대화 내용
                  </span>
                  <div
                    style={{
                      flex: 1,
                      height: "1px",
                      background: "rgba(0, 0, 0, 0.08)",
                    }}
                  />
                </div>

                {/* 메시지 목록 */}
                {aiMessages.map((m) => {
                  const isMine = Number(m.sender_id) === Number(myUserId);
                  const sid = Number(m.sender_id);
                  const prof =
                    m?.user ||
                    profiles?.[sid] ||
                    friends?.find?.((f) => Number(f.user_id) === sid) ||
                    {};
                  const displayName =
                    prof?.nickname || prof?.name || m.sender_name || `사용자 #${sid}`;
                  const avatar = prof?.profile_image || m.sender_avatar;

                  return (
                    <ChatBubbleAI
                      key={m.message_id}
                      message={m}
                      isMine={isMine}
                      name={displayName}
                      avatarUrl={avatar}
                      onImageClick={onOpenImage}
                      isSelected={aiSelected.has(m.message_id)}
                      onSelect={onToggleSelectMsg}
                    />
                  );
                })}
              </>
            )}
          </div>

          {/* AI 모달 하단 (채팅방 필드 스타일 복사) */}
          <div
            style={{
              height: 53,
              padding: 12,
              background: "#fff",
              borderTop: "1px solid #eee",
              display: "flex",
              alignItems: "center",
              justifyContent: "flex-end",
              gap: 8,
            }}
          >
            <button
              onClick={onClose}
              disabled={aiLoading}
              style={{
                padding: "8px 12px",
                borderRadius: 8,
                border: "1px solid #ddd",
                background: "#fff",
                fontSize: 13,
              }}
            >
              취소
            </button>
            <button
              onClick={onSubmit}
              disabled={aiLoading}
              style={{
                padding: "8px 12px",
                borderRadius: 8,
                border: "none",
                background: "#4f46e5",
                color: "#fff",
                fontSize: 13,
              }}
            >
              {aiLoading ? "전송 중…" : "선택 전송"}
            </button>
          </div>
        </div>
      </div>
    )
  );
};

export default AIModal;
