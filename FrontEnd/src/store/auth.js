import { create } from "zustand";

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
  logout: () => set({ isAuthenticated: false, user: null }),
}));
