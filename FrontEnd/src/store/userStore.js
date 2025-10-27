import { create } from "zustand";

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
    console.warn("Failed to save to localStorage", key, e);
  }
};

export const useUserStore = create((set, get) => ({
  me: loadJSON("user_me", {
    id: 1,
    name: "김싸피",
    email: "me@example.com",
    avatarUrl: "",
  }),
  friends: loadJSON("user_friends", [
    { id: 2, name: "이작가", avatarUrl: "" },
    { id: 3, name: "박작가", avatarUrl: "" },
  ]),
  profiles: loadJSON("user_profiles", {}), // { [id]: profile }
  presence: loadJSON("user_presence", {}), // { [id]: { online, lastSeen } }

  setMe: (partial) => {
    const next = { ...get().me, ...partial };
    set({ me: next });
    saveJSON("user_me", next);
  },

  addFriend: (user) => {
    const { friends } = get();
    if (friends.some((f) => f.id === user.id)) return;
    const next = [...friends, user];
    set({ friends: next });
    saveJSON("user_friends", next);
  },

  removeFriend: (id) => {
    const next = get().friends.filter((f) => f.id !== id);
    set({ friends: next });
    saveJSON("user_friends", next);
  },

  setPresence: (id, presence) => {
    const next = { ...get().presence, [id]: presence };
    set({ presence: next });
    saveJSON("user_presence", next);
  },

  cacheProfile: (profile) => {
    const next = { ...get().profiles, [profile.id]: profile };
    set({ profiles: next });
    saveJSON("user_profiles", next);
  },
}));
