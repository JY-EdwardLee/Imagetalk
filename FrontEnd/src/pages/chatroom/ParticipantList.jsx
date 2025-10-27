// 채팅 참여자 목록
const ParticipantList = ({
  participants = [],
  onContextMenu = () => {},
  ownerId,
}) => {
  return (
    <ul className="participant__list">
      {participants.map((u) => (
        <li
          key={u.id}
          className="participant__item"
          onContextMenu={(e) => onContextMenu(e, u)}
        >
          <div className="participant__avatar">
            {u.avatarUrl ? (
              <img src={u.avatarUrl} alt={u.name} />
            ) : (
              <span>{(u.name || "?").charAt(0)}</span>
            )}
          </div>
          <div className="participant__name">
            {u.name}
            {u.id === ownerId && <span className="participant__crown">👑</span>}
          </div>
        </li>
      ))}
    </ul>
  );
};

export default ParticipantList;
