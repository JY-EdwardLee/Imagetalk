//
import "./ProfileImage.css";
import { useState, useEffect } from "react";

const getInitials = (name = "") => {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 0) return "";
  if (parts.length === 1) return parts[0].slice(0, 1).toUpperCase();
  return (parts[0][0] + parts[1][0]).toUpperCase();
};

const ProfileImage = ({ name = "", size = 40, src = "" }) => {
  const style = { width: size, height: size };
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    // reset failure when src changes
    setFailed(false);
  }, [src]);
  const hasImg = src && !failed;
  return (
    <div className="profile-image" style={style}>
      {hasImg ? (
        <img
          className="profile-image__img"
          src={src}
          alt={name}
          style={{
            ...style,
            width: style.width,
            height: style.height,
            objectFit: "cover",
            objectPosition: "center",
          }}
          referrerPolicy="no-referrer"
          onError={() => setFailed(true)}
        />
      ) : (
        <span className="profile-image__text">{getInitials(name)}</span>
      )}
    </div>
  );
};

export default ProfileImage;
