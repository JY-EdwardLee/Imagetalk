// 친구 리스트
import ProfileImage from "../../components/ProfileImage";
import "./FriendList.css";

const FriendList = ({ items = [], onClickItem = () => {} }) => {
  return (
    <div className="friend-list">
      {items.map((f) => (
        <button
          key={f.id}
          className="friend-list__item"
          onClick={() => onClickItem(f)}
        >
          <ProfileImage name={f.name} size={32} />
          <span className="friend-list__name">{f.name}</span>
        </button>
      ))}
    </div>
  );
};

export default FriendList;
