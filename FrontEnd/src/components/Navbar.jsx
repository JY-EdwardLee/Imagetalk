// 네비게이션바
import { NavLink } from "react-router-dom";

const Navbar = () => {
  return (
    <nav
      style={{
        display: "flex",
        gap: "12px",
        padding: "8px 12px",
        borderBottom: "1px solid #eee",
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
    </nav>
  );
};

export default Navbar;
