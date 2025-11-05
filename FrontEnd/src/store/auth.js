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
   loginModalOpen: false,
   setAuthenticated: v => set({ isAuthenticated: v }),
   setUser: u => set({ user: u }),
   setLoading: v => set({ loading: v }),
   setError: e => set({ error: e }),
   setRedirectPath: p => set({ redirectPath: p || '/chatlist' }),
   setLoginModalOpen: v => set({ loginModalOpen: !!v }),
   bootstrap: async () => {
      set({ loading: true });
      try {
         await api.post('/auth/refresh', {});
         let user = null;
         try {
            const me1 = await api.get('/auth/me');
            user = me1?.data || null;
         } catch {
            try {
               const me2 = await api.get('/auth/users/me');
               user = me2?.data || null;
            } catch {}
         }
         if (user) set({ user });
         set({ isAuthenticated: true });
      } catch {
         set({ isAuthenticated: false, user: null });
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
      set({ isAuthenticated: false, user: null, loginModalOpen: false });
   },
}));
