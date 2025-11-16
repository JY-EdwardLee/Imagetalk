// 친구 추가 모달
import { useState, useEffect } from "react";
import { useToast } from "../../hooks/useToast";
import "./AddFriendModal.css";

const AddFriendModal = ({ onClose = () => {}, onAdd = () => {} }) => {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { showToast } = useToast();
  const DOMAIN_OPTIONS = [
    "@naver.com",
    "@gmail.com",
    "@daum.net",
    "@hanmail.net",
    "@yahoo.com",
    "@outlook.com",
    "@nate.com",
    "@kakao.com",
  ];
  const [showDomainList, setShowDomainList] = useState(false);
  const [domainItems, setDomainItems] = useState(DOMAIN_OPTIONS);
  const [domainActive, setDomainActive] = useState(-1);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const handleSubmit = async () => {
    if (!email) {
      setError("이메일을 입력해주세요.");
      return;
    }
    setError("");
    setLoading(true);
    try {
      await onAdd({ email });
      showToast("친구 요청을 보냈습니다!");
      setEmail("");
      setShowDomainList(false);
      setDomainActive(-1);
    } catch (e) {
      const msg = e?.message || "요청에 실패했어요.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="addfriend-backdrop" onClick={onClose}>
      <div className="addfriend-modal" onClick={(e) => e.stopPropagation()}>
        <div className="addfriend-head">
          <strong>친구 추가</strong>
          <button className="addfriend-close" onClick={onClose} aria-label="닫기">
            ×
          </button>
        </div>
        <div className="addfriend-field">
          <label style={{ fontSize: "0.75rem" }}>이메일</label>
          <div style={{ position: "relative" }}>
            <input
              className="addfriend-input"
              placeholder="이메일을 입력하세요."
              type="email"
              value={email}
              onChange={(e) => {
                const v = e.target.value;
                setEmail(v);
                if (error) setError("");
                const at = v.indexOf("@");
                const local = at >= 0 ? v.slice(0, at) : v;
                const typed = at >= 0 ? v.slice(at) : "";
                if (local && !v.endsWith(" ")) {
                  const items = DOMAIN_OPTIONS.filter((d) =>
                    typed ? d.startsWith(typed.toLowerCase()) : true,
                  );
                  setDomainItems(items);
                  setShowDomainList(items.length > 0);
                  setDomainActive(-1);
                } else {
                  setShowDomainList(false);
                  setDomainActive(-1);
                }
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  if (showDomainList && domainItems.length > 0) {
                    const at = email.indexOf("@");
                    const local = at >= 0 ? email.slice(0, at) : email;
                    if (domainActive >= 0 && local) {
                      e.preventDefault();
                      const domain = domainItems[domainActive];
                      setEmail(local + domain);
                      setShowDomainList(false);
                      return;
                    }
                    if (!email.includes("@") && local) {
                      e.preventDefault();
                      setEmail(local + domainItems[0]);
                      setShowDomainList(false);
                      return;
                    }
                  }
                  handleSubmit();
                  return;
                }
                if (!showDomainList || domainItems.length === 0) return;
                if (e.key === "ArrowDown") {
                  e.preventDefault();
                  setDomainActive((prev) => {
                    const next = prev + 1;
                    return next >= domainItems.length ? 0 : next;
                  });
                } else if (e.key === "ArrowUp") {
                  e.preventDefault();
                  setDomainActive((prev) => {
                    const next = prev - 1;
                    return next < 0 ? domainItems.length - 1 : next;
                  });
                } else if (e.key === "Escape") {
                  setShowDomainList(false);
                }
              }}
              onBlur={() => {
                setTimeout(() => setShowDomainList(false), 100);
              }}
              onFocus={() => {
                const v = email;
                const at = v.indexOf("@");
                const local = at >= 0 ? v.slice(0, at) : v;
                const typed = at >= 0 ? v.slice(at) : "";
                if (local) {
                  const items = DOMAIN_OPTIONS.filter((d) =>
                    typed ? d.startsWith(typed.toLowerCase()) : true,
                  );
                  setDomainItems(items);
                  setShowDomainList(items.length > 0);
                }
              }}
            />
            {showDomainList && domainItems.length > 0 && (
              <ul
                style={{
                  position: "absolute",
                  left: 0,
                  right: 0,
                  top: "100%",
                  marginTop: 4,
                  background: "#fff",
                  border: "0.0625rem solid #e5e7eb",
                  borderRadius: 6,
                  boxShadow: "0 0.375rem 1.25rem rgba(0,0,0,0.08)",
                  zIndex: 20,
                  listStyle: "none",
                  padding: 4,
                  maxHeight: 200,
                  overflowY: "auto",
                  fontSize: 12,
                }}
              >
                {domainItems.map((d, idx) => {
                  const at = email.indexOf("@");
                  const local = at >= 0 ? email.slice(0, at) : email;
                  return (
                    <li
                      key={d}
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={() => {
                        if (!local) return;
                        setEmail(local + d);
                        setShowDomainList(false);
                      }}
                      style={{
                        padding: "0.5rem 0.625rem",
                        borderRadius: 4,
                        cursor: "pointer",
                        background: idx === domainActive ? "#f3f4f6" : "transparent",
                      }}
                    >
                      {local}
                      <span style={{ color: "#6b7280" }}>{d}</span>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
          {error && <div className="addfriend-error">{error}</div>}
        </div>
        <div className="addfriend-actions">
          <button
            className="addfriend-btn addfriend-btn--primary"
            onClick={handleSubmit}
            disabled={loading}
          >
            {loading ? "요청 중..." : "추가"}
          </button>
        </div>
      </div>
    </div>
  );
};

export default AddFriendModal;
