// 일정 탭 구분 (내 일정만, 전체 일정, 공유 일정만)
// 굳이 있어야하나 고민
import "./PlanTab.css";

const PlanTab = ({ activeTab = "mine", onChangeTab = () => {}, projectId = null }) => {
  // 프로젝트 페이지에서는 탭을 숨김
  if (projectId) {
    return null;
  }
  
  return (
    <div className="plan-tab">
      <span
        className={`plan-tab__item ${activeTab === "mine" ? "is-active" : ""}`}
        onClick={() => onChangeTab("mine")}
      >
        내 일정만 보기
      </span>
      <span className="plan-tab__divider">|</span>
      <span
        className={`plan-tab__item ${activeTab === "channel" ? "is-active" : ""}`}
        onClick={() => onChangeTab("channel")}
      >
        채널 일정 보기
      </span>
      <span className="plan-tab__divider">|</span>
      <span
        className={`plan-tab__item ${activeTab === "all" ? "is-active" : ""}`}
        onClick={() => onChangeTab("all")}
      >
        전체 일정 보기
      </span>
    </div>
  );
};

export default PlanTab;
