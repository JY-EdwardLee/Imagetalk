import { useMemo, useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import useDrawingStore from '../../store/drawingStore';
import { getStorageData } from '../../apis/storageApi';
import { createCanvas } from '../../apis/chatApi';
import ImageList from './ImageList';
import './StoragePage.css';
import FilterIcon from '../../assets/filter.png';

const UserStoragePage = () => {
   const images = useChatStore(s => s.storageImages);
   const storageLoading = useChatStore(s => s.storageLoading);
   const storageError = useChatStore(s => s.storageError);
   const setStorageData = useChatStore(s => s.setStorageData);
   const setStorageLoading = useChatStore(s => s.setStorageLoading);
   const setStorageError = useChatStore(s => s.setStorageError);
   const chats = useChatStore(s => s.chats);
   const me = useUserStore(s => s.me);
   const navigate = useNavigate();
   const [query, setQuery] = useState('');
   const [topTab, setTopTab] = useState('ALL'); // ALL | MINE | BOOKMARK
   const [selectedPids, setSelectedPids] = useState([]); // multi-select
   const [isMobile, setIsMobile] = useState(false);
   const [filterOpen, setFilterOpen] = useState(false);

   // 이미지 클릭 시 캔버스로 라우팅
   const handleImageClick = async img => {
      console.log(img);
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
      console.log('canvasId :', canvasId);
      console.log('mediaId :', mediaId);
      console.log('project :', project);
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

   // 전체 보관함 데이터 로드
   useEffect(() => {
      const loadStorageData = async () => {
         if (!me?.user_id) return;

         try {
            setStorageLoading(true);
            setStorageError(null);
            const data = await getStorageData(me.user_id);
            setStorageData(data.items, data.bookmarkedIds);
         } catch (error) {
            console.error('보관함 데이터 로드 실패:', error);
            setStorageError('데이터를 불러오는데 실패했습니다.');
         }
      };

      loadStorageData();
   }, [me?.user_id, setStorageData, setStorageLoading, setStorageError]);

   useEffect(() => {
      if (typeof window === 'undefined' || !window.matchMedia) return;
      const mq = window.matchMedia('(max-width: 431px)');
      const handler = e => setIsMobile(e.matches);
      setIsMobile(mq.matches);
      mq.addEventListener('change', handler);
      return () => mq.removeEventListener('change', handler);
   }, []);

   // If route has pid, that takes precedence; otherwise use multi-selected list
   const effectivePids = useMemo(() => {
      const unique = Array.from(new Set((selectedPids || []).map(Number).filter(Number.isFinite)));
      return unique;
   }, [selectedPids]);

   const projectNameMap = useMemo(() => {
      const map = new Map();
      (chats || []).forEach(c => {
         const pid = Number(c.id ?? c.project_id);
         const name =
            (typeof c.name === 'string' && c.name) ||
            (typeof c.project_name === 'string' && c.project_name) ||
            (typeof c.projectTitle === 'string' && c.projectTitle) ||
            '';
         if (Number.isFinite(pid) && name) {
            map.set(pid, name.toLowerCase());
         }
      });
      return map;
   }, [chats]);

   const filtered = useMemo(() => {
      let base = images;
      if (effectivePids.length > 0) {
         const set = new Set(effectivePids.map(Number));
         base = base.filter(img => set.has(Number(img.project_id)));
      }

      if (topTab === 'MINE') {
         base = base.filter(img => Number(img.sender_id) === Number(me?.user_id));
      } else if (topTab === 'BOOKMARK') {
         base = base.filter(img => img.bookmarked === true);
      }

      if (!query) return base;
      const q = query.toLowerCase();
      return base.filter(img => {
         const pidNum = Number(img.project_id);
         const projectName = projectNameMap.get(pidNum) || '';
         const createdAtStr = new Date(img.created_at || Date.now()).toLocaleString().toLowerCase();
         return projectName.includes(q) || String(img.project_id).includes(q) || createdAtStr.includes(q);
      });
   }, [images, query, effectivePids, topTab, me?.user_id, projectNameMap]);

   // 로딩 상태 표시
   if (storageLoading) {
      return (
         <div className="storage-page">
            <div className="storage-header">
               <h2 className="storage-title">전체 보관함</h2>
            </div>
            <div
               style={{
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  height: '12.5rem',
                  color: '#666',
               }}>
               로딩 중...
            </div>
         </div>
      );
   }

   // 에러 상태 표시
   if (storageError) {
      return (
         <div className="storage-page">
            <div className="storage-header">
               <h2 className="storage-title">전체 보관함</h2>
            </div>
            <div
               style={{
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  height: '12.5rem',
                  color: '#e74c3c',
               }}>
               {storageError}
            </div>
         </div>
      );
   }

   return (
      <div className="storage-page storage-page--global">
         <div className="storage-search">
            <div className="storage-search-inner">
               <input
                  type="text"
                  placeholder="프로젝트 이름을 검색해보세요."
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  className="search-input"
               />
               {isMobile && (
                  <button
                     type="button"
                     className={`storage-filter-btn ${selectedPids.length > 0 ? 'is-active' : ''}`}
                     onClick={() => setFilterOpen(v => !v)}>
                     <img src={FilterIcon} alt="채팅방 필터" className="storage-filter-icon" />
                  </button>
               )}
            </div>
            {isMobile && filterOpen && (
               <div className="storage-filter-dropdown">
                  <button
                     type="button"
                     onClick={() => {
                        setSelectedPids([]);
                        setFilterOpen(false);
                     }}
                     className={`storage-filter-option ${selectedPids.length === 0 ? 'is-active' : ''}`}>
                     전체 채팅방
                  </button>
                  {chats.map(c => {
                     const idStr = String(c.id);
                     const active = selectedPids.includes(idStr);
                     return (
                        <button
                           key={c.id}
                           type="button"
                           onClick={() => {
                              setSelectedPids(prev => {
                                 if (prev.includes(idStr)) {
                                    return prev.filter(p => p !== idStr);
                                 }
                                 return [...prev, idStr];
                              });
                           }}
                           className={`storage-filter-option ${active ? 'is-active' : ''}`}>
                           {c.name}
                        </button>
                     );
                  })}
               </div>
            )}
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

         {!isMobile && (
            <div className="storage-chatbar">
               <h4 style={{ margin: 0, fontSize: '0.75rem', color: '#666', marginBottom: '0.5rem' }}>채팅방 필터</h4>
               <button
                  onClick={() => setSelectedPids([])}
                  className={`chat-btn ${selectedPids.length === 0 ? 'is-active' : ''}`}>
                  전체 채팅방
               </button>
               {chats.map(c => (
                  <button
                     key={c.id}
                     onClick={() => {
                        if (selectedPids.includes(String(c.id))) {
                           setSelectedPids(selectedPids.filter(p => p !== String(c.id)));
                        } else {
                           setSelectedPids([...selectedPids, String(c.id)]);
                        }
                     }}
                     className={`chat-btn ${selectedPids.includes(String(c.id)) ? 'is-active' : ''}`}>
                     {c.name}
                  </button>
               ))}
            </div>
         )}

         <div className="storage-content">
            <ImageList items={filtered} onClickItem={handleImageClick} />
         </div>
      </div>
   );
};

export default UserStoragePage;
