// 친구 리스트
import ProfileImage from "../../components/ProfileImage";
import "./FriendList.css";

const FriendList = ({ items = [], onClickItem = () => {} }) => {
  return (
    <div className="friend-list">
      {items.map((f) => (
        <button
          key={f.user_id ?? f.id}
          className="friend-list__item"
          onClick={() => onClickItem(f)}
        >
          <ProfileImage
            name={f.nickname || f.name}
            src={f.profile_image}
            size={32}
          />
          <span className="friend-list__name">{f.nickname || f.name}</span>
        </button>
      ))}
    </div>
  );
};

export default FriendList;
