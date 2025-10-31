import { create } from "zustand";
import { tokenManager } from "../apis/Baseapi";
import { useUserStore } from "./userStore";

export const useAuthStore = create((set) => ({
  isAuthenticated: false,
  user: null,
  loading: false,
  error: null,
  redirectPath: "/chatlist",
  setAuthenticated: (v) => set({ isAuthenticated: v }),
  setUser: (u) => set({ user: u }),
  setLoading: (v) => set({ loading: v }),
  setError: (e) => set({ error: e }),
  setRedirectPath: (p) => set({ redirectPath: p || "/chatlist" }),
  logout: () => {
    try { tokenManager.clearTokens(); } catch {}
    try { useUserStore.getState().resetAll(); } catch {}
    set({ isAuthenticated: false, user: null });
  },
}));
