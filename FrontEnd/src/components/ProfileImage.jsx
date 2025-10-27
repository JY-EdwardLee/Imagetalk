//
import "./ProfileImage.css";

const getInitials = (name = "") => {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 0) return "";
  if (parts.length === 1) return parts[0].slice(0, 1).toUpperCase();
  return (parts[0][0] + parts[1][0]).toUpperCase();
};

const ProfileImage = ({ name = "", size = 40, src = "" }) => {
  const style = { width: size, height: size };
  return (
    <div className="profile-image" style={style}>
      {src ? (
        <img
          className="profile-image__img"
          src={src}
          alt={name}
          style={style}
        />
      ) : (
        <span className="profile-image__text">{getInitials(name)}</span>
      )}
    </div>
  );
};

export default ProfileImage;
