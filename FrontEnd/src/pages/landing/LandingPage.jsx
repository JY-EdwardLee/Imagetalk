// 메인 랜딩 페이지
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "../../store/auth";
import ProjectCreateModal from "../chatlist/ProjectCreateModal";
import { createProject } from "../../apis/chatApi";
import { useChatStore } from "../../store/chatStore";
import { useUserStore } from "../../store/userStore";
import SideNav from "../../components/SideNav";
import Intro from "../../assets/intro.svg";
import "./LandingPage.css";

const LandingPage = () => {
  const navigate = useNavigate();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const [projectOpen, setProjectOpen] = useState(false);
  const hydrateProjects = useChatStore((s) => s.hydrateProjects);
  const meId = useUserStore((s) => s.me?.id);

  const handleCreateProject = async (name, participantIds) => {
    try {
      const result = await createProject({
        name,
        owner_id: meId,
        participant_ids: participantIds,
      });
      await hydrateProjects();
      return result;
    } catch (e) {
      console.error("프로젝트 생성 실패", e);
      throw e;
    }
  };

  const [isNarrow, setIsNarrow] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.matchMedia && window.matchMedia("(max-width: 431px)").matches;
  });

  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(max-width: 431px)");
    const handler = (e) => setIsNarrow(e.matches);
    setIsNarrow(mq.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  return (
    <div
      style={{
        display: "flex",
        minHeight: "calc(100dvh - 3.0625rem)",
        paddingLeft: isAuthenticated && !isNarrow ? 60 : 0,
      }}
    >
      {/* 로그인 시 사이드바 표시 */}
      {isAuthenticated && <SideNav />}
      
      <div className="landing-root" style={{ flex: 1 }}>
      <img src={Intro} alt="" aria-hidden className="landing-illustration" />
      <section className="landing-section">
        <div className="landing-title">
          <span style={{ color: "#4E7AFE" }}>이미지톡</span>
          <span>과 함께 </span>
          <span style={{ color: "#4E7AFE" }}>어디서든 피드백</span>
          <span>을 시작해보세요.</span>
        </div>
        <p className="landing-desc">
          이미지톡은 다국어 번역과 이미지 협업을 지원하는 메신저입니다.
        </p>
        <div className="landing-actions">
          {!isAuthenticated ? (
            <button onClick={() => navigate("/login")} className="btn-primary">
              로그인
            </button>
          ) : (
            <>
              <button onClick={() => setProjectOpen(true)} className="btn-primary">
                채팅생성
              </button>
              <button
                onClick={() => window.alert("멤버초대 기능은 추후 구현 예정입니다.")}
                className="btn-secondary"
              >
                멤버초대
              </button>
              <button onClick={() => navigate("/friend")} className="btn-tertiary">
                DM보내기
              </button>
            </>
          )}
        </div>
      </section>
        {projectOpen && (
          <ProjectCreateModal
            onClose={() => setProjectOpen(false)}
            onCreate={handleCreateProject}
          />
        )}
      </div>
    </div>
  );
};

export default LandingPage;
