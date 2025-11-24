// 이미지 목록 컴포넌트
import { useMemo } from 'react';
import { useChatStore } from '../../store/chatStore';
import './ImageList.css';

const ImageList = ({ items = [], onClickItem = () => {}, emptyText = '보관된 이미지가 없습니다.' }) => {
   const chats = useChatStore(s => s.chats);
   const nameMap = useMemo(() => {
      const m = {};
      chats.forEach(c => {
         m[String(c.id)] = c.name;
      });
      return m;
   }, [chats]);
   const grouped = useMemo(() => {
      const sorted = [...(items || [])].sort((a, b) => {
         const ta = new Date(a?.created_at || 0).getTime();
         const tb = new Date(b?.created_at || 0).getTime();
         return tb - ta;
      });
      const map = new Map();
      sorted.forEach(it => {
         const d = new Date(it?.created_at || Date.now());
         const key = d.toLocaleDateString();
         if (!map.has(key)) map.set(key, []);
         map.get(key).push(it);
      });
      return Array.from(map.entries()).map(([date, list]) => ({ date, list }));
   }, [items]);
   if (!items?.length) {
      return <div style={{ padding: 12, color: '#666', fontSize: 12 }}>{emptyText}</div>;
   }

   return (
      <div>
         {grouped.map(group => (
            <div key={group.date} className="date-section">
               <div className="date-header">
                  <span className="date-header__title">{group.date}</span>
                  <div className="date-header__divider" />
               </div>
               <div className="image-grid">
                  {group.list.map(img => (
                     <button key={img.id} onClick={() => onClickItem(img)} className="image-card">
                        <div className="thumb">
                           <img src={img.dataUrl} alt={`img-${img.id}`} className="thumb-img" />
                        </div>
                        <div className="meta">
                           <div className="meta-top">
                              <span className="chatname">{nameMap[String(img.project_id)] || '알 수 없는 채팅방'}</span>
                           </div>
                           {/* <div className="tags">
                              {(Array.isArray(img.tags) ? img.tags : []).length > 0 ? (
                                 (img.tags || []).map((tag, idx) => (
                                    <span key={idx} className="tag-chip">
                                       #{String(tag)}
                                    </span>
                                 ))
                              ) : (
                                 <span className="placeholder-tag">#해시태그</span>
                              )}
                           </div> */}
                        </div>
                     </button>
                  ))}
               </div>
            </div>
         ))}
      </div>
   );
};

export default ImageList;
