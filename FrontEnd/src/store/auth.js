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
   setUser: u => {
      set({ user: u });
      if (u) {
         try {
            useUserStore.getState().setMeFull(u);
         } catch {
            void 0;
         }
      } else {
         try {
            useUserStore.getState().softDeleteMe();
         } catch {
            void 0;
         }
      }
   },
   setLoading: v => set({ loading: v }),
   setError: e => set({ error: e }),
   setRedirectPath: p => set({ redirectPath: p || '/' }),
   setLoginModalOpen: v => set({ loginModalOpen: !!v }),
   login: userData => {
      set({
         isAuthenticated: true,
         user: userData,
         loginModalOpen: false,
      });
      // userStore에도 사용자 정보 동기화
      useUserStore.getState().setMeFull(userData);
   },
   bootstrap: async () => {
      set({ loading: true });
      try {
         const path = typeof window !== 'undefined' && window.location ? window.location.pathname || '' : '';
         const isAuthRoute =
            path === '/' ||
            path === '/login' ||
            path === '/setup-email' ||
            /\/(google|kakao|naver)\/redirect$/.test(path);
         if (isAuthRoute) {
            set({ isAuthenticated: false, user: null });
            try {
               useUserStore.getState().softDeleteMe();
            } catch {
               void 0;
            }
         } else {
            await api.post('/auth/refresh', {});
            let user = null;
            try {
               const me2 = await api.get('/auth/users/me');
               user = me2?.data || null;
            } catch {
               // 두 번째 사용자 정보 조회 실패 시 무시
            }
            if (user) {
               set({ user });
               // userStore에도 사용자 정보 동기화
               useUserStore.getState().setMeFull(user);
            }
            set({ isAuthenticated: true });
         }
      } catch {
         set({ isAuthenticated: false, user: null });
         // userStore도 초기화
         useUserStore.getState().softDeleteMe();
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
