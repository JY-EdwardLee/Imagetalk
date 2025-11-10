// 메인 랜딩 페이지 (비로그인 상태)
import { useNavigate } from "react-router-dom";
import Intro from "../../assets/intro.svg";
import "./LandingPage.css";

const LandingPage = () => {
  const navigate = useNavigate();

  return (
    <div className="landing-root">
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
          <button onClick={() => navigate("/login")} className="btn-primary">
            채팅생성
          </button>
          <button
            onClick={() => navigate("/login")}
            className="btn-secondary"
          >
            멤버초대
          </button>
          <button onClick={() => navigate("/login")} className="btn-tertiary">
            DM보내기
          </button>
        </div>
      </section>
    </div>
  );
};

export default LandingPage;
