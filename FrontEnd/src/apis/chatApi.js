// Chat REST API module
// Base URL uses VITE_API_BASE_URL (e.g., https://dev.ssafy-playcon.co.kr/api)

const API_BASE = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || '';
const withSlash = (s) => (s && s.endsWith('/') ? s : `${s || ''}/`);

export async function fetchProjects(user_id) {
  if (user_id == null) throw new Error('fetchProjects requires user_id');
  const url = `${withSlash(API_BASE)}chat/projects/${Number(user_id)}`;
  const res = await fetch(url, { credentials: 'include' });
  if (!res.ok) throw new Error(`fetchProjects failed: ${res.status}`);
  return res.json();
}

