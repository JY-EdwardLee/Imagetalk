export const withSlash = (s) => (s?.endsWith("/") ? s : `${s}/`);

export const isDataUrl = (v) => typeof v === "string" && v.startsWith("data:");

export const buildImageUrl = (userId, fileName, mediaBase) => {
  const base = withSlash(mediaBase || "");
  const uid = Number(userId);
  if (!Number.isFinite(uid) || !fileName || isDataUrl(fileName)) return null;
  return `${base}media/${uid}/${fileName}`;
};

export const formatDateKey = (iso) => {
  const d = new Date(iso || Date.now());
  if (isNaN(d)) return "unknown";
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const da = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${da}`;
};

export const formatDateLabel = (iso) => {
  const d = new Date(iso || Date.now());
  if (isNaN(d)) return "";
  const today = new Date();
  const ymd = (x) => `${x.getFullYear()}-${x.getMonth() + 1}-${x.getDate()}`;
  const todayKey = ymd(today);
  const yesterday = new Date(today);
  yesterday.setDate(today.getDate() - 1);
  const yKey = ymd(yesterday);
  const key = ymd(d);
  if (key === todayKey) return "오늘";
  if (key === yKey) return "어제";
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}.${mm}.${dd}`;
};
