// 네비게이션바
import { NavLink, useNavigate } from "react-router-dom";
import { useAuthStore } from "../store/auth";
import * as authApi from "../apis/authApi";

const Navbar = () => {
  const navigate = useNavigate();
  const logout = useAuthStore((s) => s.logout);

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
        padding: "8px 12px",
        borderBottom: "1px solid #eee",
        alignItems: "center",
      }}
    >
      <NavLink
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
      </NavLink>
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
    </nav>
  );
};

export default Navbar;
