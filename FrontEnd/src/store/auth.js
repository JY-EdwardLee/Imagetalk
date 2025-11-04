import { create } from 'zustand';
import api, { tokenManager } from '../apis/Baseapi';
import { useUserStore } from './userStore';

export const useAuthStore = create(set => ({
   isAuthenticated: false,
   user: null,
   loading: false,
   initialized: false,
   error: null,
   redirectPath: '/chatlist',
   setAuthenticated: v => set({ isAuthenticated: v }),
   setUser: u => set({ user: u }),
   setLoading: v => set({ loading: v }),
   setError: e => set({ error: e }),
   setRedirectPath: p => set({ redirectPath: p || '/chatlist' }),
   bootstrap: async () => {
      set({ loading: true });
      try {
         await api.post('/auth/refresh', {});
         set({ isAuthenticated: true });
      } catch {
         set({ isAuthenticated: false });
      } finally {
         set({ initialized: true, loading: false });
      }
   },
   logout: () => {
      try {
         tokenManager.clearTokens();
      } catch {
         void 0;
      }
      try {
         useUserStore.getState().resetAll();
      } catch {
         void 0;
      }
      set({ isAuthenticated: false, user: null });
   },
}));
