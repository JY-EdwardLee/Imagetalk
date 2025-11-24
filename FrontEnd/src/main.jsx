import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import './index.css';
import App from './App.jsx';
import { userApi } from './apis/totalGetApi.js';
import { useUserStore } from './store/userStore';
import { useAuthStore } from './store/auth';

async function bootstrapAndRender() {
   try {
      const path = window.location?.pathname || '';
      const isAuthRoute =
         path === '/login' || path === '/setup-email' || /\/(google|kakao|naver)\/redirect$/.test(path);
      if (!isAuthRoute) {
         const me = await userApi.getCurrentUser();
         if (me) {
            const { setMeFull } = useUserStore.getState();
            const { setUser, setAuthenticated } = useAuthStore.getState();
            if (typeof setMeFull === 'function') {
               setMeFull(me);
            }
            if (typeof setUser === 'function') {
               setUser(me);
            }
            if (typeof setAuthenticated === 'function') {
               setAuthenticated(true);
            }
         }
      }
   } catch (e) {
      const status = e?.response?.status;
      if (status !== 401) {
         console.warn('bootstrap: failed to load current user', e);
      }
   } finally {
      createRoot(document.getElementById('root')).render(
         <BrowserRouter>
            <App />
         </BrowserRouter>,
      );
   }
}

bootstrapAndRender();
