import { useMemo, useCallback } from "react";
import { useUserStore } from "../../store/userStore";
import "./ProjectImage.css";
import ProfileImage from "../../components/ProfileImage";

// 채팅 대표 이미지 (DM: 상대 프로필, 프로젝트: 2x2 그리드 최대 4명, 나 제외)
const ProjectImage = ({
  type = "project",
  name,
  myUserId,
  participants = [],
  profile_images = [], // profile_images prop 추가
  size = 44,
  unread = 0,
}) => {
  const me = useUserStore((s) => s.me);
  const profiles = useUserStore((s) => s.profiles);
  const friends = useUserStore((s) => s.friends);

  const resolveUserById = useCallback(
    (uid) => {
      if (uid == null) return null;
      return (
        profiles?.[uid] || friends?.find?.((f) => f.user_id === uid) || null
      );
    },
    [profiles, friends],
  );

  const resolveUserByName = useCallback(
    (n) => {
      if (!n) return null;
      const byFriend = friends?.find?.((f) => f.nickname === n || f.name === n);
      if (byFriend) return byFriend;
      // search profiles map
      if (profiles) {
        for (const uid of Object.keys(profiles)) {
          const p = profiles[uid];
          if (p?.nickname === n || p?.name === n) return p;
        }
      }
      return null;
    },
    [friends, profiles],
  );

  const dmUser = useMemo(() => {
    if (type !== "dm") return null;
    const myId = myUserId ?? me?.user_id;

    // profile_images가 있으면 첫 번째 이미지 사용 (DM은 2명이므로 상대방 이미지)
    if (Array.isArray(profile_images) && profile_images.length > 0) {
      // 내 프로필 이미지와 다른 이미지를 상대방으로 사용
      const myProfileImage = me?.profile_image;
      const otherImage =
        profile_images.find((img) => img !== myProfileImage) ||
        profile_images[0];
      return {
        user_id: 1, // 임시 ID
        nickname: name || "상대방",
        name: name || "상대방",
        profile_image: otherImage,
      };
    }

    // profile_images가 없으면 기존 participants 로직 사용
    if (Array.isArray(participants) && participants.length > 0) {
      const other = participants.find((p) => (p.user_id ?? p.id) !== myId);
      if (other) {
        return (
          resolveUserById(other.user_id ?? other.id) || {
            ...other,
            nickname: other.nickname ?? other.name,
            profile_image: other.profile_image ?? other.avatarUrl,
          }
        );
      }
    }
    // Fallback: try resolve by chat name
    const u = resolveUserByName(name);
    return u || null;
  }, [
    type,
    name,
    participants,
    profile_images,
    myUserId,
    me?.user_id,
    me?.profile_image,
    resolveUserById,
    resolveUserByName,
  ]);

  const projectUsers = useMemo(() => {
    const myId = Number(myUserId ?? me?.user_id);
    if (type === "dm") return [];

    // profile_images가 있으면 우선적으로 사용
    if (Array.isArray(profile_images) && profile_images.length > 0) {
      return profile_images.slice(0, 4).map((imageUrl, index) => ({
        user_id: index,
        name: `참여자 ${index + 1}`,
        nickname: `참여자 ${index + 1}`,
        profile_image: imageUrl,
      }));
    }

    // profile_images가 없으면 기존 participants 로직 사용
    const invited = Array.isArray(participants) ? participants : [];
    const resolved = invited
      .map((p) => {
        const uid = Number(p.user_id ?? p.id);
        if (!uid || uid === myId) return null;
        return {
          user_id: uid,
          name: p.name ?? p.nickname ?? "",
          nickname: p.nickname ?? p.name ?? "",
          profile_image: p.profile_image ?? "",
        };
      })
      .filter(Boolean)
      .slice(0, 4);
    return resolved;
  }, [type, participants, profile_images, myUserId, me?.user_id]);

  const cellStyle = {
    width: "50%",
    height: "50%",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
  };

  return (
    <div
      className="project-image"
      style={{ width: size, height: size, position: "relative" }}
    >
      {type === "dm" ? (
        <div
          style={{
            width: "100%",
            height: "100%",
            borderRadius: Math.max(12, Math.round(size * 0.22)),
            overflow: "hidden",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "#ffffffff",
          }}
        >
          <ProfileImage
            name={dmUser?.nickname || dmUser?.name || name}
            src={dmUser?.profile_image || ""}
            size={size}
          />
        </div>
      ) : (
        (() => {
          const count = projectUsers.length;
          const wrapStyle = {
            width: "100%",
            height: "100%",
            borderRadius: 8,
            border: "0.0625rem solid rgb(243 243 243)",
            overflow: "hidden",
            position: "relative",
          };
          const renderAvatar = (u, key, stylePx) => {
            const displayName = u?.nickname || u?.name || name;
            const sz = stylePx.size;
            const pos = stylePx.pos;
            return (
              <div
                key={key}
                style={{
                  position: "absolute",
                  left: pos.left,
                  right: pos.right,
                  top: pos.top,
                  bottom: pos.bottom,
                }}
              >
                <div
                  style={{
                    width: sz,
                    height: sz,
                    borderRadius: Math.max(15, Math.round(sz * 0.22)),
                    overflow: "hidden",
                    border: "0.0625rem solid #fff",
                    boxSizing: "border-box",
                    background: "#ffffffff",
                  }}
                >
                  <ProfileImage
                    name={displayName}
                    src={u?.profile_image || ""}
                    size={sz}
                  />
                </div>
              </div>
            );
          };

          if (count <= 1) {
            // Single other participant (rare in project). Fill whole area.
            return (
              <div style={wrapStyle}>
                {projectUsers[0]
                  ? renderAvatar(projectUsers[0], 0, {
                      size: size,
                      pos: { left: 0, top: 0 },
                    })
                  : null}
              </div>
            );
          }
          if (count === 2) {
            // Two avatars diagonal layout (approx like the sample):
            // top-left and bottom-right, each ~70% size with slight overlap
            const sz = 0.7; // 70%
            const px = Math.round(size * sz);
            return (
              <div style={wrapStyle}>
                {renderAvatar(projectUsers[0], 0, {
                  size: px,
                  pos: { left: 0, top: 0 },
                  borderRadius: 15,
                })}
                {renderAvatar(projectUsers[1], 1, {
                  size: px,
                  pos: { right: 0, bottom: 0 },
                  borderRadius: 15,
                })}
              </div>
            );
          }
          if (count === 3) {
            // Triangle layout: one at top-center, two at bottom left/right, each ~58%
            const sz = 0.58;
            const px = Math.round(size * sz);
            return (
              <div style={wrapStyle}>
                <div
                  style={{
                    position: "absolute",
                    left: "50%",
                    transform: "translateX(-50%)",
                    top: 0,
                  }}
                >
                  <div
                    style={{
                      width: px,
                      height: px,
                      borderRadius: Math.max(15, Math.round(px * 0.22)),
                      overflow: "hidden",
                      border: "0.0625rem solid #fff",
                      boxSizing: "border-box",
                      background: "#ffffffff",
                    }}
                  >
                    <ProfileImage
                      name={
                        projectUsers[0]?.nickname ||
                        projectUsers[0]?.name ||
                        name
                      }
                      src={projectUsers[0]?.profile_image || ""}
                      size={px}
                    />
                  </div>
                </div>
                {renderAvatar(projectUsers[1], 1, {
                  size: px,
                  pos: { left: 0, bottom: 0 },
                })}
                {renderAvatar(projectUsers[2], 2, {
                  size: px,
                  pos: { right: 0, bottom: 0 },
                })}
              </div>
            );
          }
          // 4 or more: 2x2 grid of first 4
          return (
            <div
              style={{
                width: "100%",
                height: "100%",
                display: "flex",
                flexWrap: "wrap",
                borderRadius: 8,
                overflow: "hidden",
              }}
            >
              {[0, 1, 2, 3].map((idx) => {
                const u = projectUsers[idx];
                const displayName = u?.nickname || u?.name;
                return (
                  <div key={idx} style={cellStyle}>
                    <div
                      style={{
                        width: "100%",
                        height: "100%",
                        borderRadius: 15,
                        border: "0.0625rem solid #fff",
                        overflow: "hidden",
                        boxSizing: "border-box",
                        background: "#ffffffff",
                      }}
                    >
                      <ProfileImage
                        name={displayName || name}
                        src={u?.profile_image || ""}
                        size={Math.floor(size / 2)}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          );
        })()
      )}
      {unread > 0 && <span className="project-image__badge">{unread}</span>}
    </div>
  );
};

export default ProjectImage;
