// 네비게이션바
import { NavLink, useNavigate } from "react-router-dom";
import { useAuthStore } from "../store/auth";
import * as authApi from "../apis/authApi.js";
import Logo from "../assets/logo 4.png";

const Navbar = () => {
  const navigate = useNavigate();
  const logout = useAuthStore((s) => s.logout);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const setLoginModalOpen = useAuthStore((s) => s.setLoginModalOpen);

  const handleLogout = async () => {
    try {
      // 서버에 로그아웃 API 호출
      await authApi.logout();
    } catch (error) {
      console.error("로그아웃 API 호출 실패:", error);
      // API 호출 실패해도 클라이언트 로그아웃은 진행
    } finally {
      // 클라이언트 상태 초기화
      logout();
      navigate("/login", { replace: true });
    }
  };

  return (
    <nav
      style={{
        display: "flex",
        gap: "12px",
        padding: "18px 23px",
        borderBottom: "1px solid rgba(255, 255, 255, 0.2)",
        alignItems: "center",
        background: "rgba(255, 255, 255, 0.8)",
        backdropFilter: "blur(12px)",
        WebkitBackdropFilter: "blur(12px)",
        boxShadow: "0 4px 32px rgba(0, 0, 0, 0.08)",
        position: "sticky",
        top: 0,
        zIndex: 10,
      }}
    >
      <button
        onClick={() => navigate("/")}
        aria-label="home"
        style={{
          border: "none",
          background: "transparent",
          padding: 0,
          cursor: "pointer",
          display: "flex",
          alignItems: "center",
          marginRight: 8,
        }}
      >
        <img src={Logo} alt="IMAGE talk" style={{ height: 28 }} />
      </button>
      {/* <NavLink
        to="/chatlist"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        채팅
      </NavLink>
      <NavLink
        to="/friend"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        친구
      </NavLink>
      <NavLink
        to="/daily"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        일정
      </NavLink>
      <NavLink
        to="/storage"
        style={({ isActive }) => ({
          color: isActive ? "#1976d2" : "#333",
          textDecoration: "none",
        })}
      >
        보관함
      </NavLink> */}
      {isAuthenticated ? (
        <button
          onClick={handleLogout}
          style={{
            marginLeft: "auto",
            padding: "4px 12px",
            fontSize: "14px",
            color: "#666",
            backgroundColor: "transparent",
            border: "1px solid #ddd",
            borderRadius: "4px",
            cursor: "pointer",
          }}
          onMouseOver={(e) => {
            e.currentTarget.style.backgroundColor = "#f5f5f5";
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.backgroundColor = "transparent";
          }}
        >
          로그아웃
        </button>
      ) : (
        <button
          onClick={() => setLoginModalOpen(true)}
          style={{
            marginLeft: "auto",
            padding: "4px 12px",
            fontSize: "14px",
            color: "#666",
            backgroundColor: "transparent",
            border: "1px solid #ddd",
            borderRadius: "4px",
            cursor: "pointer",
          }}
          onMouseOver={(e) => {
            e.currentTarget.style.backgroundColor = "#f5f5f5";
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.backgroundColor = "transparent";
          }}
        >
          로그인
        </button>
      )}
    </nav>
  );
};

export default Navbar;
