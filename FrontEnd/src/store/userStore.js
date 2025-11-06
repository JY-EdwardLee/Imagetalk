import { create } from 'zustand';

// helper: normalize to ERD shape (module scope to avoid TDZ on store init)
const normalizeUser = u => {
   if (!u) return null;
   const nowIso = new Date().toISOString();
   return {
      user_id: u.user_id ?? u.id ?? 0,
      friend_id: u.friend_id ?? null,
      email: u.email ?? '',
      name: u.name ?? '',
      nickname: u.nickname ?? u.name ?? '',
      language: u.language ?? 'ko',
      profile_image: u.profile_image ?? u.avatarUrl ?? '',
      social_provider: u.social_provider ?? u.provider ?? '',
      created_at: u.created_at ?? nowIso,
      updated_at: u.updated_at ?? nowIso,
      is_deleted: u.is_deleted ?? false,
   };
};

export const useUserStore = create((set, get) => ({
   me: (() => {
      const userId = localStorage.getItem('user_me_id');
      return userId ? { user_id: parseInt(userId) } : null;
   })(),

   // 친구 목록
   friends: [],

   // 프로필 캐시
   profiles: {},

   // 프레즌스 상태
   presence: {},

   setMe: partial => {
      const base = { ...get().me, ...partial, updated_at: new Date().toISOString() };
      const next = normalizeUser(base);
      set({ me: { user_id: next.user_id } });
      localStorage.setItem('user_me_id', next.user_id.toString());
   },

   setMeFull: user => {
      const next = normalizeUser(user);
      set({ me: { user_id: next.user_id } });
      localStorage.setItem('user_me_id', next.user_id.toString());
   },

   addFriend: user => {
      const { friends } = get();
      const u = normalizeUser(user);
      if (!u) return;
      if (friends.some(f => f.user_id === u.user_id)) return;
      const next = [...friends, u];
      set({ friends: next });
   },

   setFriends: users => {
      const arr = Array.isArray(users) ? users.map(u => normalizeUser(u)).filter(Boolean) : [];
      set({ friends: arr });
   },

   removeFriend: user_id => {
      const nowIso = new Date().toISOString();
      const next = get().friends.map(f => (f.user_id === user_id ? { ...f, is_deleted: true, updated_at: nowIso } : f));
      set({ friends: next });
   },

   setPresence: (user_id, presence) => {
      const next = { ...get().presence, [user_id]: presence };
      set({ presence: next });
   },

   cacheProfile: profile => {
      const u = normalizeUser(profile);
      if (!u) return;
      const next = { ...get().profiles, [u.user_id]: u };
      set({ profiles: next });
   },

   softDeleteMe: () => {
      set({ me: null });
      localStorage.removeItem('user_me_id');
   },

   resetAll: () => {
      set({ me: null, friends: [], profiles: {}, presence: {} });
      try {
         localStorage.removeItem('user_me_id');
      } catch {
         // ignore cleanup errors
      }
   },
}));
