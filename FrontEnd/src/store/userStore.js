import { create } from 'zustand';

const STORAGE_KEY_ID = 'user_me_id';
const STORAGE_KEY_DATA = 'user_me_data';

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

const persistMe = me => {
   try {
      if (me && me.user_id != null) {
         localStorage.setItem(STORAGE_KEY_ID, String(me.user_id));
         localStorage.setItem(STORAGE_KEY_DATA, JSON.stringify(me));
      } else {
         localStorage.removeItem(STORAGE_KEY_ID);
         localStorage.removeItem(STORAGE_KEY_DATA);
      }
   } catch {
      // ignore storage failures
   }
};

const loadInitialMe = () => {
   try {
      const stored = localStorage.getItem(STORAGE_KEY_DATA);
      if (stored) {
         const parsed = JSON.parse(stored);
         const normalized = normalizeUser(parsed);
         if (normalized) return normalized;
      }
   } catch {
      // ignore parse failures
   }
   try {
      const userId = localStorage.getItem(STORAGE_KEY_ID);
      if (userId) {
         const idNum = parseInt(userId, 10);
         if (Number.isFinite(idNum)) {
            return { user_id: idNum };
         }
      }
   } catch {
      // ignore read failures
   }
   return null;
};

export const useUserStore = create((set, get) => ({
   me: loadInitialMe(),

   // 친구 목록
   friends: [],

   // 프로필 캐시
   profiles: {},

   // 프레즌스 상태
   presence: {},

   setMe: partial => {
      const merged = {
         ...(get().me || {}),
         ...partial,
         updated_at: new Date().toISOString(),
      };
      const next = normalizeUser(merged);
      set({ me: next });
      persistMe(next);
   },

   setMeFull: user => {
      const merged = {
         ...(get().me || {}),
         ...(user || {}),
      };
      const next = normalizeUser(merged);
      set({ me: next });
      persistMe(next);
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
      persistMe(null);
   },

   resetAll: () => {
      set({ me: null, friends: [], profiles: {}, presence: {} });
      persistMe(null);
   },
}));
