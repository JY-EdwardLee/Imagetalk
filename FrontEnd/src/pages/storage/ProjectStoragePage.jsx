import { useMemo, useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import useDrawingStore from '../../store/drawingStore';
import { getProjectStorageData } from '../../apis/storageApi';
import { createCanvas } from '../../apis/chatApi';
import ImageList from './ImageList';
import './StoragePage.css';

const ProjectStoragePage = () => {
   const [projectImages, setProjectImages] = useState([]);
   const [loading, setLoading] = useState(false);
   const [error, setError] = useState(null);
   const [bookmarkedIds, setBookmarkedIds] = useState(new Set());
   const toggleBookmark = useChatStore(s => s.toggleBookmark);
   const chats = useChatStore(s => s.chats);
   const me = useUserStore(s => s.me);
   const { projectId } = useParams();
   const navigate = useNavigate();
   const pid = projectId ? Number(projectId) : null;
   const [query, setQuery] = useState('');
   const [topTab, setTopTab] = useState('ALL'); // ALL | MINE | BOOKMARK

   // 이미지 클릭 시 캔버스로 라우팅
   const handleImageClick = async img => {
      const imageSrc = img?.dataUrl || img?.file_url || null;
      if (!imageSrc) return;
      const project = Number(img?.project_id);
      const rawCanvasId = img?.canvas_id ?? img?.canvasId ?? img?.canvas?.canvas_id;
      const canvasId = rawCanvasId != null ? Number(rawCanvasId) : null;
      const mediaId = Number(img?.id);
      const myUserId = Number(me?.user_id) || 1;

      // 항상 캔버스에서 해당 이미지를 표시하도록 전역 상태 설정
      try {
         useDrawingStore.getState().setCanvasImageUrl(imageSrc);
      } catch (e) {
         void e;
      }

      // 1) 이미 캔버스 ID가 있으면 그대로 이동
      if (Number.isFinite(canvasId)) {
         console.log('[nav] to canvas by id', canvasId);
         navigate(`/canvas/${canvasId}`);
         return;
      }

      // 2) 백엔드에 캔버스 방 생성 요청 (media_id, project_id 필요)
      if (Number.isFinite(mediaId) && Number.isFinite(project)) {
         try {
            const data = await createCanvas({
               userId: Number(myUserId),
               mediaId: Number(mediaId),
               projectId: Number(project),
            });
            const newCanvasId = Number(data?.canvas_id ?? data?.canvas?.canvas_id ?? data?.canvas_room?.canvas_id);
            if (Number.isFinite(newCanvasId)) {
               console.log('[nav] to new canvas', newCanvasId);
               navigate(`/canvas/${newCanvasId}`);
               return;
            }
         } catch (e) {
            console.warn('[canvas create error]', e);
         }
      }

      // 3) 실패 시: 최소한 캔버스 페이지로 이동해 로컬 캔버스로 사용
      console.log('[nav] fallback to /canvas');
      navigate('/canvas');
   };

   // 프로젝트별 보관함 데이터 로드
   useEffect(() => {
      const loadProjectStorageData = async () => {
         if (!me?.user_id || !pid) return;

         try {
            setLoading(true);
            setError(null);
            const data = await getProjectStorageData(pid, me.user_id);
            setProjectImages(data.items);
            setBookmarkedIds(data.bookmarkedIds);
         } catch (error) {
            console.error('프로젝트 보관함 데이터 로드 실패:', error);
            setError('데이터를 불러오는데 실패했습니다.');
         } finally {
            setLoading(false);
         }
      };

      loadProjectStorageData();
   }, [me?.user_id, pid]);

   const filtered = useMemo(() => {
      // 프로젝트 이미지는 이미 해당 프로젝트의 것만 있으므로 추가 필터링 불필요
      let base = projectImages;

      if (topTab === 'MINE') {
         base = base.filter(img => Number(img.sender_id) === Number(me?.user_id));
      } else if (topTab === 'BOOKMARK') {
         base = base.filter(img => img.bookmarked === true);
      }

      if (!query) return base;
      const q = query.toLowerCase();
      return base.filter(
         img =>
            String(img.project_id).includes(q) ||
            new Date(img.created_at || Date.now()).toLocaleString().toLowerCase().includes(q),
      );
   }, [projectImages, query, topTab, me?.user_id]);

   // 로딩 상태 표시
   if (loading) {
      return (
         <div className="storage-page">
            <div className="storage-header">
               <button onClick={() => navigate(-1)} aria-label="뒤로가기" className="back-btn">
                  <svg
                     width="18"
                     height="18"
                     viewBox="0 0 24 24"
                     fill="none"
                     stroke="currentColor"
                     strokeWidth="2"
                     strokeLinecap="round"
                     strokeLinejoin="round">
                     <polyline points="15 18 9 12 15 6"></polyline>
                     <line x1="9" y1="12" x2="21" y2="12"></line>
                  </svg>
               </button>
               <h2 className="storage-title">채팅방 보관함</h2>
            </div>
            <div
               style={{
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  height: '200px',
                  color: '#666',
               }}>
               로딩 중...
            </div>
         </div>
      );
   }

   // 에러 상태 표시
   if (error) {
      return (
         <div className="storage-page">
            <div className="storage-header">
               <button onClick={() => navigate(-1)} aria-label="뒤로가기" className="back-btn">
                  <svg
                     width="18"
                     height="18"
                     viewBox="0 0 24 24"
                     fill="none"
                     stroke="currentColor"
                     strokeWidth="2"
                     strokeLinecap="round"
                     strokeLinejoin="round">
                     <polyline points="15 18 9 12 15 6"></polyline>
                     <line x1="9" y1="12" x2="21" y2="12"></line>
                  </svg>
               </button>
               <h2 className="storage-title">채팅방 보관함</h2>
            </div>
            <div
               style={{
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  height: '200px',
                  color: '#e74c3c',
               }}>
               {error}
            </div>
         </div>
      );
   }

   return (
      <div className="storage-page">
         <div className="storage-header">
            <button onClick={() => navigate(-1)} aria-label="뒤로가기" className="back-btn">
               <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="#333"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round">
                  <polyline points="15 18 9 12 15 6"></polyline>
                  <line x1="9" y1="12" x2="21" y2="12"></line>
               </svg>
            </button>
            <h2 className="storage-title">{chats.find(c => Number(c.id) === Number(pid))?.name || ''}의 보관함</h2>
         </div>

         {/* search bar above filter chips (content column) */}
         <div className="storage-search">
            <input
               value={query}
               onChange={e => setQuery(e.target.value)}
               placeholder="해시태그나 프로젝트 이름을 검색해보세요."
               className="search-input"
            />
         </div>

         <div className="storage-top-tabs">
            {[
               { key: 'ALL', label: 'ALL' },
               { key: 'MINE', label: '내가 등록한 자료' },
               { key: 'BOOKMARK', label: '북마크' },
            ].map(t => (
               <button
                  key={t.key}
                  onClick={() => setTopTab(t.key)}
                  className={`tab-btn ${topTab === t.key ? 'is-active' : ''}`}>
                  {t.label}
               </button>
            ))}
         </div>

         <div className="storage-content">
            <ImageList items={filtered} onClickItem={handleImageClick} />
         </div>
      </div>
   );
};

export default ProjectStoragePage;
