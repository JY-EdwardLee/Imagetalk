import { useUserStore } from "../../store/userStore";
import ProfileImage from "../../components/ProfileImage";

// 채팅 참여자 목록
const ParticipantList = ({
  participants = [],
  onContextMenu = () => {},
  ownerId,
  myUserId,
}) => {
  const me = useUserStore((s) => s.me);
  const profiles = useUserStore((s) => s.profiles);
  return (
    <ul className="participant__list">
      {participants.map((u) => {
        const isMe = u.id === myUserId || u.user_id === myUserId;
        const uid = u.user_id ?? u.id;
        const displayName = isMe
          ? me?.nickname || me?.name || u.nickname || u.name
          : u.nickname || u.name;
        const imgSrc = isMe
          ? me?.profile_image || u.profile_image || u.avatarUrl
          : u.profile_image;
        return (
          <li
            key={uid ?? displayName}
            className="participant__item"
            onContextMenu={(e) => onContextMenu(e, u)}
          >
            <div className="participant__avatar">
              <ProfileImage name={displayName} src={imgSrc || ""} size={30} />
            </div>
            <div className="participant__name">
              {displayName}
              {isMe && <span className="participant__me"> (나)</span>}
              {u.id === ownerId && (
                <span className="participant__crown">👑</span>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
};

export default ParticipantList;
