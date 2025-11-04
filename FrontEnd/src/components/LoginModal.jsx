import GoogleLoginButton from "../pages/login/GoogleLoginButton.jsx";
import KakaoLoginButton from "../pages/login/KakaoLoginButton.jsx";
import NaverLoginButton from "../pages/login/NaverLoginButton.jsx";
import { useAuthStore } from "../store/auth.js";

export default function LoginModal({ open, onClose }) {
  const setLoading = useAuthStore((s) => s.setLoading);
  const setRedirectPath = useAuthStore((s) => s.setRedirectPath);

  if (!open) return null;

  const handleGoogle = () => {
    const clientId = import.meta.env.VITE_GOOGLE_AUTH_CLIENT_ID;
    const redirectUri = import.meta.env.VITE_GOOGLE_REDIRECT_URI || `${window.location.origin}/google/redirect`;
    const scope =
      import.meta.env.VITE_GOOGLE_SCOPE ||
      "https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile";
    const stateArray = new Uint8Array(16);
    crypto.getRandomValues(stateArray);
    const state = Array.from(stateArray)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");

    sessionStorage.setItem("oauth_state_google", state);
    setRedirectPath("/chatlist");
    setLoading(true);

    const params = new URLSearchParams({
      client_id: clientId,
      redirect_uri: redirectUri,
      response_type: "code",
      scope,
      access_type: "offline",
      include_granted_scopes: "true",
      state,
      prompt: "consent",
    });
    window.location.href = `https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`;
  };

  const handleKakao = () => {
    const clientId = import.meta.env.VITE_KAKAO_REST_API_KEY;
    const redirectUri = import.meta.env.VITE_KAKAO_REDIRECT_URI || `${window.location.origin}/kakao/redirect`;
    const stateArray = new Uint8Array(16);
    crypto.getRandomValues(stateArray);
    const state = Array.from(stateArray)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
    sessionStorage.setItem("oauth_state_kakao", state);
    setRedirectPath("/chatlist");
    setLoading(true);
    const params = new URLSearchParams({
      client_id: clientId,
      redirect_uri: redirectUri,
      response_type: "code",
    });
    window.location.href = `https://kauth.kakao.com/oauth/authorize?${params.toString()}`;
  };

  const handleNaver = () => {
    const clientId = import.meta.env.VITE_NAVER_CLIENT_ID;
    const redirectUri = import.meta.env.VITE_NAVER_REDIRECT_URI || `${window.location.origin}/naver/redirect`;
    const stateArray = new Uint8Array(16);
    crypto.getRandomValues(stateArray);
    const state = Array.from(stateArray)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
    sessionStorage.setItem("oauth_state_naver", state);
    setRedirectPath("/chatlist");
    setLoading(true);
    const params = new URLSearchParams({
      response_type: "code",
      client_id: clientId,
      redirect_uri: redirectUri,
      state: state,
    });
    window.location.href = `https://nid.naver.com/oauth2.0/authorize?${params.toString()}`;
  };

  return (
    <div style={{ position: "fixed", inset: 0, zIndex: 1000 }}>
      <div
        onClick={onClose}
        style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.35)" }}
      />
      <div
        role="dialog"
        aria-modal="true"
        style={{
          position: "relative",
          zIndex: 1001,
          width: "min(420px, 92vw)",
          margin: "25vh auto 0",
          background: "#fff",
          borderRadius: 16,
          padding: 24,
          boxShadow: "0 20px 60px rgba(0,0,0,0.25)",
        }}
      >
        <button
          onClick={onClose}
          aria-label="닫기"
          style={{
            position: "absolute",
            top: 8,
            right: 10,
            border: 0,
            background: "transparent",
            fontSize: 20,
            color: "#666",
            cursor: "pointer",
            padding: 4,
            lineHeight: 1,
          }}
        >
          ×
        </button>
        <div style={{ textAlign: "center", marginBottom: 12 }}>
          <div style={{ fontSize: 20, fontWeight: 800 }}>로그인</div>
          <div style={{ color: "#666", fontSize: 13, marginTop: 6 }}>소셜 계정으로 간편하게 시작하세요</div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <GoogleLoginButton onClick={handleGoogle} />
          <KakaoLoginButton onClick={handleKakao} />
          <NaverLoginButton onClick={handleNaver} />
        </div>
      </div>
    </div>
  );
}
