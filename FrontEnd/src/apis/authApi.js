/**
 * 인증/인가 관련 API 모듈
 *
 * 주의: GET 관련 API는 totalGetApi.js로 이전되었습니다.
 * 사용자 조회 관련 함수는 totalGetApi.js의 userApi를 사용하세요.
 */

import api from "./Baseapi";

/**
 * 로그아웃 API 호출
 * - 서버에서 Refresh Token을 DB에서 삭제
 * - HttpOnly Cookie 삭제
 */
export const logout = async () => {
  try {
    const { data } = await api.post("/auth/logout");
    return data;
  } catch (error) {
    console.error("로그아웃 API 오류:", error);
    throw error;
  }
};

/**
 * 토큰 갱신 API 호출
 */
export const refreshToken = async () => {
  try {
    const { data } = await api.post("/auth/refresh");
    return data;
  } catch (error) {
    console.error("토큰 갱신 API 오류:", error);
    throw error;
  }
};

/**
 * 임시 로그인: 이메일만으로 로그인
 */
export const emailLogin = async (email) => {
  try {
    const { data } = await api.post("/auth/login", { email });
    return data;
  } catch (error) {
    console.error("임시 로그인 API 오류:", error);
    throw error;
  }
};

/**
 * 내 프로필 수정: PATCH /auth/users/me
 * - JSON(application/json): { email?, nickname?, language?, profile_image?(URL) }
 * - Multipart(form-data): fields(email?, nickname?, language?) + file (이미지 Blob)
 *   profile_image가 data URL일 경우 파일 업로드 처리
 */
export const updateCurrentUser = async ({
  email,
  nickname,
  language,
  profile_image,
} = {}) => {
  const isString = typeof profile_image === "string";
  const isDataUrl = isString && /^data:image\//.test(profile_image);
  const isFileLike =
    profile_image instanceof File || profile_image instanceof Blob;

  const send = async (method, body, headers) => {
    if (method === "PATCH")
      return api.patch("/auth/users/me", body, { headers });
    if (method === "PUT") return api.put("/auth/users/me", body, { headers });
    return api.request({ url: "/auth/users/me", method, data: body, headers });
  };

  try {
    // 1) 파일 또는 Blob인 경우: 그냥 multipart로
    if (isFileLike || isDataUrl) {
      const fd = new FormData();

      if (email != null) fd.append("email", email);
      if (nickname != null) fd.append("nickname", nickname);
      if (language != null) fd.append("language", language);

      let blob = profile_image;
      let filename = "avatar.png";

      if (isDataUrl) {
        // data URL -> Blob
        const res = await fetch(profile_image);
        blob = await res.blob();
        const mime = blob.type || "image/png";
        const ext = mime.split("/")[1] || "png";
        filename = `avatar.${ext}`;
      } else if (profile_image instanceof File) {
        filename = profile_image.name || "avatar.png";
      }

      fd.append("file", blob, filename);

      let res = await send("PATCH", fd, {});
      if (res.status === 405) {
        res = await send("PUT", fd, {});
      }
      return res.data;
    }

    // 2) 파일이 아니라 URL 문자열이거나 이미지 미변경: JSON
    const payload = {};
    if (email != null) payload.email = email;
    if (nickname != null) payload.nickname = nickname;
    if (language != null) payload.language = language;
    if (profile_image != null) payload.profile_image = profile_image;

    let res = await send("PATCH", payload, {
      "Content-Type": "application/json",
    });
    if (res.status === 405) {
      res = await send("PUT", payload, {
        "Content-Type": "application/json",
      });
    }
    return res.data;
  } catch (error) {
    console.error("내 프로필 수정 API 오류:", error);
    throw error;
  }
};


export const deleteCurrentUser = async () => {
  try {
    const { data } = await api.delete("/auth/users/me");
    return data;
  } catch (error) {
    console.error("회원 탈퇴 API 오류:", error);
    throw error;
  }
};

// 마이그레이션 가이드:
// - getCurrentUser() -> totalGetApi.user.getCurrentUser()
// - getUserById(id) -> totalGetApi.user.getUserById(id)
