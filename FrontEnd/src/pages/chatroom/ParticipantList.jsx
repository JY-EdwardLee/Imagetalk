import { useMemo } from "react";
import { useUserStore } from "../../store/userStore";
import ProfileImage from "../../components/ProfileImage";

// 채팅 참여자 목록
const ParticipantList = ({
  participants = [],
  onContextMenu = () => {},
  ownerId,
  myUserId,
  isDirectMessage = false,
  onClickUser = () => {},
}) => {
  const me = useUserStore((s) => s.me);
  const profiles = useUserStore((s) => s.profiles);

  // 유추 가능한 모든 단서를 활용해 방장 식별
  const derivedOwnerId = (() => {
    if (ownerId) return ownerId;
    const flagOwner = participants.find(
      (p) => p?.isOwner || p?.is_owner || (typeof p?.role === "string" && p.role.toLowerCase() === "owner") || p?.role === "OWNER" || p?.member_role === "OWNER",
    );
    if (flagOwner) return flagOwner.user_id ?? flagOwner.id;
    const commonOwnerId = participants.find((p) => Number.isFinite(Number(p?.owner_id)))?.owner_id;
    if (Number.isFinite(Number(commonOwnerId))) return Number(commonOwnerId);
    return undefined;
  })();

  // 방장인지 확인
  const isOwner = (participant) => {
    const pid = participant.id || participant.user_id;
    const roleStr = typeof participant.role === "string" ? participant.role.toLowerCase() : "";
    if (Number.isFinite(Number(derivedOwnerId))) {
      return Number(pid) === Number(derivedOwnerId);
    }
    return (
      participant.isOwner === true ||
      participant.is_owner === true ||
      roleStr === "owner" ||
      participant.role === "OWNER" ||
      participant.member_role === "OWNER"
    );
  };

  const orderedParticipants = useMemo(() => {
    const arr = Array.isArray(participants) ? participants : [];
    const owners = [];
    const others = [];
    for (const p of arr) {
      if (isOwner(p)) owners.push(p); else others.push(p);
    }
    return [...owners, ...others];
  }, [participants, derivedOwnerId]);

  return (
    <ul className="participant__list">
      {orderedParticipants.map((u) => {
        const isMe = u.id === myUserId || u.user_id === myUserId;
        const uid = u.user_id ?? u.id;

        // 1:1 채팅방에서도 본인의 실제 닉네임과 프로필 표시
        const displayName =
          u.nickname ||
          u.name ||
          (isMe && (me?.nickname || me?.name)) ||
          "알 수 없음";
        const imgSrc =
          u.profile_image || u.avatarUrl || (isMe && me?.profile_image) || "";
        const userIsOwner = isOwner(u);

        return (
          <li
            key={uid ?? displayName}
            className="participant__item"
            onContextMenu={(e) => onContextMenu(e, u)}
            onClick={() => onClickUser(u)}
          >
            <div className="participant__avatar">
              <ProfileImage name={displayName} src={imgSrc || ""} size={30} />
            </div>
            <div className="participant__name">
              {displayName}
              {!isDirectMessage && userIsOwner && (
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
