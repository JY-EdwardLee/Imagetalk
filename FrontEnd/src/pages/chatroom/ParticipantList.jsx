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

  // 방장인지 확인하는 함수
  const isOwner = (participant) => {
    const pid = participant.id || participant.user_id;
    return (
      pid === ownerId ||
      participant.isOwner ||
      participant.role === "owner" ||
      participant.is_owner
    );
  };

  return (
    <ul className="participant__list">
      {participants.map((u) => {
        const isMe = u.id === myUserId || u.user_id === myUserId;
        const uid = u.user_id ?? u.id;

        // 1:1 채팅방에서도 본인의 실제 닉네임과 프로필 표시
        const displayName =
          isMe ? (me?.nickname || me?.name || "나") :
          (u.nickname || u.name || "알 수 없음");
        const imgSrc =
          isMe ? (me?.profile_image || "") :
          (u.profile_image || u.avatarUrl || "");
        const userIsOwner = isOwner(u);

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
              {userIsOwner && (
                <span className="participant__crown" title="방장">
                  👑
                </span>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
};

export default ParticipantList;
