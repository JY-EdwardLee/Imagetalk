// 채팅 대표표 이미지
import "./ProjectImage.css";

const ProjectImage = ({ size = 44, unread = 0 }) => {
  return (
    <div className="project-image" style={{ width: size, height: size }}>
      {unread > 0 && <span className="project-image__badge">{unread}</span>}
    </div>
  );
};

export default ProjectImage;
