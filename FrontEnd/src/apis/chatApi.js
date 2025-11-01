// Chat REST API module
// Base URL uses VITE_API_BASE_URL (e.g., https://dev.ssafy-playcon.co.kr/api)

const API_BASE = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || '';
const withSlash = (s) => (s && s.endsWith('/') ? s : `${s || ''}/`);

export async function fetchProjects() {
  const url = `${withSlash(API_BASE)}chat/projects`;
  const res = await fetch(url, { credentials: 'include' });
  if (!res.ok) throw new Error(`fetchProjects failed: ${res.status}`);
  return res.json();
}

export async function createProject({ name, invited_user_ids }) {
  const url = `${withSlash(API_BASE)}chat/projects`;
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ name, invited_user_ids }),
  });
  if (!res.ok) throw new Error(`createProject failed: ${res.status}`);
  return res.json();
}
