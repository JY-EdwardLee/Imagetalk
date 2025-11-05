import { create } from 'zustand';
import api, { tokenManager } from '../apis/Baseapi';
import { useUserStore } from './userStore';

export const useAuthStore = create(set => ({
   isAuthenticated: false,
   user: null,
   loading: false,
   initialized: false,
   error: null,
   redirectPath: '/',
   loginModalOpen: false,
   setAuthenticated: v => set({ isAuthenticated: v }),
   setUser: u => set({ user: u }),
   setLoading: v => set({ loading: v }),
   setError: e => set({ error: e }),
   setRedirectPath: p => set({ redirectPath: p || '/' }),
   setLoginModalOpen: v => set({ loginModalOpen: !!v }),
   login: (userData) => {
      set({ 
         isAuthenticated: true, 
         user: userData,
         loginModalOpen: false 
      });
      // userStore에도 사용자 정보 동기화
      try {
         useUserStore.getState().setMeFull(userData);
      } catch (e) {
         console.warn('Failed to sync user with userStore:', e);
      }
   },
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
            } catch {
            // 두 번째 사용자 정보 조회 실패 시 무시
         }
         }
         if (user) {
            set({ user });
            // userStore에도 사용자 정보 동기화
            try {
               useUserStore.getState().setMeFull(user);
            } catch (e) {
               console.warn('Failed to sync user with userStore:', e);
            }
         }
         set({ isAuthenticated: true });
      } catch {
         set({ isAuthenticated: false, user: null });
         // userStore도 초기화
         try {
            useUserStore.getState().softDeleteMe();
         } catch (e) {
            console.warn('Failed to reset userStore:', e);
         }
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
