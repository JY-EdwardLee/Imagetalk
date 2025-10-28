import { useUserStore } from "../../store/userStore";

// 채팅 참여자 목록
const ParticipantList = ({
  participants = [],
  onContextMenu = () => {},
  ownerId,
  myUserId,
}) => {
  const me = useUserStore((s) => s.me);
  const profiles = useUserStore((s) => s.profiles);
  const friends = useUserStore((s) => s.friends);
  return (
    <ul className="participant__list">
      {participants.map((u) => {
        const isMe = u.id === myUserId || u.user_id === myUserId;
        const uid = u.user_id ?? u.id;
        const prof = !isMe && uid != null ? (profiles?.[uid] || friends?.find?.((f) => f.user_id === uid)) : null;
        const displayName = isMe
          ? me?.nickname || me?.name || u.nickname || u.name
          : prof?.nickname || prof?.name || u.nickname || u.name;
        const imgSrc = isMe
          ? me?.profile_image || u.profile_image || u.avatarUrl
          : prof?.profile_image || u.profile_image || u.avatarUrl;
        return (
          <li
            key={u.id}
            className="participant__item"
            onContextMenu={(e) => onContextMenu(e, u)}
          >
            <div className="participant__avatar">
              {imgSrc ? (
                <img src={imgSrc} alt={displayName} />
              ) : (
                <span>{(displayName || "?").charAt(0)}</span>
              )}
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
