// 채팅 탭 구분 
import "./ChatTab.css";

const ChatTab = ({ activeTab = "all", onChangeTab = () => {} }) => {
  return (
    <div className="chat-tab">
      <span
        className={`chat-tab__item ${activeTab === "all" ? "is-active" : ""}`}
        onClick={() => onChangeTab("all")}
      >
        전체 채팅방
      </span>
      <span className="chat-tab__divider">|</span>
      <span
        className={`chat-tab__item ${activeTab === "project" ? "is-active" : ""}`}
        onClick={() => onChangeTab("project")}
      >
        프로젝트(채널)
      </span>
      <span className="chat-tab__divider">|</span>
      <span
        className={`chat-tab__item ${activeTab === "dm" ? "is-active" : ""}`}
        onClick={() => onChangeTab("dm")}
      >
        1:1 채팅방
      </span>
    </div>
  );
};

export default ChatTab
