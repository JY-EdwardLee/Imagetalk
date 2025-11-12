import { useMemo } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

const ChatImagePage = () => {
  const { projectId, imageId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const pid = Number(projectId);
  const iid = String(imageId);

  const chatName = useMemo(() => `프로젝트 #${pid}`, [pid]);

  const imageData = useMemo(() => {
    const stateSrc = location.state?.imageSrc;
    const m = location.state?.message;
    if (stateSrc) {
      return {
        id: String(m?.media_id || m?.message_id || iid),
        dataUrl: stateSrc,
        created_at: m?.created_at,
        sender_id: m?.sender_id,
        project_id: pid,
      };
    }
    return null;
  }, [pid, iid, location.state]);

  if (!pid) {
    return <div style={{ padding: 16 }}>잘못된 채팅방입니다.</div>;
  }

  if (!imageData) {
    return (
      <div style={{ padding: 16 }}>
        이미지를 찾을 수 없습니다.
        <div style={{ marginTop: 12 }}>
          <button onClick={() => navigate(-1)}>돌아가기</button>
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: 16 }}>
      <div style={{ display: "flex", alignItems: "center", marginBottom: 12 }}>
        <Link to={`/chat/${pid}`} style={{ marginRight: 8 }}>
          ←
        </Link>
        <div style={{ fontWeight: 600 }}>{chatName}</div>
      </div>

      <div style={{ display: "flex", justifyContent: "center" }}>
        <img
          src={imageData.dataUrl}
          alt={`image-${imageId}`}
          ㅣ
          style={{ maxWidth: "90vw", maxHeight: "80vh", borderRadius: 8 }}
        />
      </div>

      <div style={{ marginTop: 12, color: "#666", fontSize: 12 }}>
        이미지 ID: {String(imageData.id)}
        <br />
        업로더: {imageData.sender_id ?? "-"}
        <br />
        생성일: {imageData.created_at ?? "-"}
      </div>
    </div>
  );
};

export default ChatImagePage;
