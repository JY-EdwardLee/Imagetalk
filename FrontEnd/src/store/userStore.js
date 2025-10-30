import { create } from 'zustand';

const loadJSON = (key, def) => {
   try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : def;
   } catch {
      return def;
   }
};

const saveJSON = (key, val) => {
   try {
      localStorage.setItem(key, JSON.stringify(val));
   } catch (e) {
      console.warn('Failed to save to localStorage', key, e);
   }
};

// helper: normalize to ERD shape (module scope to avoid TDZ on store init)
const normalizeUser = u => {
   if (!u) return null;
   const nowIso = new Date().toISOString();
   return {
      user_id: u.user_id ?? u.id ?? 0,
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
      const u = loadJSON('user_me', {
         user_id: 1,
         email: 'me@example.com',
         name: '김싸피',
         nickname: '김싸피',
         language: 'ko',
         profile_image: '',
         social_provider: '',
         created_at: new Date().toISOString(),
         updated_at: new Date().toISOString(),
         is_deleted: false,
      });
      return normalizeUser(u);
   })(),

   // 친구 목록 하드코딩
   friends: (() => {
      const arr = loadJSON('user_friends', [
         { user_id: 2, name: '강민우', email: 'lee@example.com', profile_image: '/src/assets/kang.png' },
         { user_id: 3, name: '박유현', email: 'kim@example.com', profile_image: '/src/assets/park.png' },
         {
            user_id: 4,
            name: '박작가',
            email: 'park@example.com',
            profile_image:
               'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQQFy_4xu2FVU0ujcVLz-BMwCDn2CiQyy2kGg&s',
         },
         {
            user_id: 5,
            name: '사장님',
            email: 'boss@example.com',
            profile_image: 'https://ilovecharacter.com/news/data/20250501/p1065572674315832_650_thum.png',
         },
      ]);
      return Array.isArray(arr) ? arr.map(u => normalizeUser(u)) : [];
   })(),

   // { [user_id]: profile }
   profiles: (() => {
      const obj = loadJSON('user_profiles', {});
      const out = {};
      for (const k of Object.keys(obj)) {
         const n = normalizeUser(obj[k]);
         if (n?.user_id != null) out[n.user_id] = n;
      }
      // Reconcile with current friends list to override stale avatars/names
      try {
         const rawFriends = loadJSON('user_friends', []);
         if (Array.isArray(rawFriends)) {
            for (const f of rawFriends) {
               const nf = normalizeUser(f);
               if (nf?.user_id != null) out[nf.user_id] = nf;
            }
         }
      } catch {}
      return out;
   })(),

   // { [user_id]: { online, lastSeen } }
   presence: loadJSON('user_presence', {}),

   setMe: partial => {
      const base = { ...get().me, ...partial, updated_at: new Date().toISOString() };
      const next = normalizeUser(base);
      set({ me: next });
      saveJSON('user_me', next);
   },

   addFriend: user => {
      const { friends } = get();
      const u = normalizeUser(user);
      if (!u) return;
      if (friends.some(f => f.user_id === u.user_id)) return;
      const next = [...friends, u];
      set({ friends: next });
      saveJSON('user_friends', next);
   },

   removeFriend: user_id => {
      const next = get().friends.filter(f => f.user_id !== user_id);
      set({ friends: next });
      saveJSON('user_friends', next);
   },

   setPresence: (user_id, presence) => {
      const next = { ...get().presence, [user_id]: presence };
      set({ presence: next });
      saveJSON('user_presence', next);
   },

   cacheProfile: profile => {
      const u = normalizeUser(profile);
      if (!u) return;
      const next = { ...get().profiles, [u.user_id]: u };
      set({ profiles: next });
      saveJSON('user_profiles', next);
   },

   softDeleteMe: () => {
      const me = get().me;
      const next = { ...me, is_deleted: true, updated_at: new Date().toISOString() };
      set({ me: next });
      saveJSON('user_me', next);
   },
}));
