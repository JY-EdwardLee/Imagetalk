import React, { useState } from 'react';
import useDrawingStore from '../../store/drawingStore';

const LayerIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <rect x="7" y="7" width="10" height="10" rx="1" />
   </svg>
);

const EyeIcon = ({ visible }) => (
   <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      {visible ? (
         <>
            <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
            <circle cx="12" cy="12" r="3" />
         </>
      ) : (
         <>
            <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
            <line x1="1" y1="1" x2="23" y2="23" />
         </>
      )}
   </svg>
);

const UserIcon = () => (
   <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
   </svg>
);

export default function LayerPanel({ position, onClose }) {
   const { 
      layers, 
      currentLayerId, 
      layerVisibility, 
      toggleLayerVisibility,
      setCurrentLayerId,
      findMyLayerId 
   } = useDrawingStore();
   
   const [isCollapsed, setIsCollapsed] = useState(false);
   
   // 내 레이어 ID 찾기
   const myUserId = 1; // 실제로는 userStore에서 가져와야 함
   const myLayerId = findMyLayerId(myUserId);

   const handleLayerClick = (layerId) => {
      setCurrentLayerId(layerId);
   };

   const handleVisibilityToggle = (e, layerId) => {
      e.stopPropagation(); // 레이어 선택 이벤트 방지
      toggleLayerVisibility(layerId);
   };

   return (
      <div
         style={{
            position: 'absolute',
            left: position.x,
            top: position.y,
            width: isCollapsed ? 48 : 280,
            backgroundColor: '#fff',
            borderRadius: 12,
            boxShadow: '0 4px 20px rgba(0,0,0,0.15)',
            border: '1px solid #e5e7eb',
            overflow: 'hidden',
            zIndex: 2000,
            transition: 'width 0.2s ease',
         }}>
         {/* Header */}
         <div
            style={{
               padding: '12px 16px',
               backgroundColor: '#f8fafc',
               borderBottom: '1px solid #e5e7eb',
               display: 'flex',
               alignItems: 'center',
               justifyContent: 'space-between',
               cursor: 'pointer',
            }}
            onClick={() => setIsCollapsed(!isCollapsed)}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
               <LayerIcon />
               {!isCollapsed && (
                  <span style={{ fontSize: '14px', fontWeight: 600, color: '#374151' }}>
                     레이어
                  </span>
               )}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
               {!isCollapsed && (
                  <button
                     onClick={(e) => {
                        e.stopPropagation();
                        onClose();
                     }}
                     style={{
                        width: 20,
                        height: 20,
                        border: 'none',
                        background: 'none',
                        cursor: 'pointer',
                        color: '#6b7280',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                     }}>
                     <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <line x1="18" y1="6" x2="6" y2="18" />
                        <line x1="6" y1="6" x2="18" y2="18" />
                     </svg>
                  </button>
               )}
               <button
                  style={{
                     width: 20,
                     height: 20,
                     border: 'none',
                     background: 'none',
                     cursor: 'pointer',
                     color: '#6b7280',
                     display: 'flex',
                     alignItems: 'center',
                     justifyContent: 'center',
                     transform: isCollapsed ? 'rotate(180deg)' : 'rotate(0deg)',
                     transition: 'transform 0.2s',
                  }}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                     <polyline points="6 9 12 15 18 9" />
                  </svg>
               </button>
            </div>
         </div>

         {/* Layer List */}
         {!isCollapsed && (
            <div style={{ padding: '8px', maxHeight: '400px', overflowY: 'auto' }}>
               {layers.length === 0 ? (
                  <div
                     style={{
                        padding: '20px',
                        textAlign: 'center',
                        color: '#9ca3af',
                        fontSize: '13px',
                     }}>
                     레이어가 없습니다
                  </div>
               ) : (
                  layers
                     .sort((a, b) => b.canvas_layer_id - a.canvas_layer_id) // 최신 레이어가 위로
                     .map(layer => {
                        const isVisible = layerVisibility[layer.canvas_layer_id] !== false;
                        const isCurrentLayer = layer.canvas_layer_id === currentLayerId;
                        const isMyLayer = layer.canvas_layer_id === myLayerId;

                        return (
                           <div
                              key={layer.canvas_layer_id}
                              onClick={() => handleLayerClick(layer.canvas_layer_id)}
                              style={{
                                 padding: '10px 12px',
                                 borderRadius: 8,
                                 backgroundColor: isCurrentLayer ? '#eff6ff' : '#fff',
                                 border: isCurrentLayer ? '1px solid #3b82f6' : '1px solid #e5e7eb',
                                 marginBottom: '6px',
                                 cursor: 'pointer',
                                 display: 'flex',
                                 alignItems: 'center',
                                 gap: 8,
                                 transition: 'all 0.2s',
                              }}
                              onMouseEnter={(e) => {
                                 if (!isCurrentLayer) {
                                    e.currentTarget.style.backgroundColor = '#f9fafb';
                                 }
                              }}
                              onMouseLeave={(e) => {
                                 if (!isCurrentLayer) {
                                    e.currentTarget.style.backgroundColor = '#fff';
                                 }
                              }}>
                              {/* Visibility Toggle */}
                              <button
                                 onClick={(e) => handleVisibilityToggle(e, layer.canvas_layer_id)}
                                 style={{
                                    width: 24,
                                    height: 24,
                                    border: 'none',
                                    background: 'none',
                                    cursor: 'pointer',
                                    color: isVisible ? '#374151' : '#9ca3af',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    borderRadius: 4,
                                    padding: 2,
                                 }}
                                 title={isVisible ? '레이어 숨기기' : '레이어 표시'}>
                                 <EyeIcon visible={isVisible} />
                              </button>

                              {/* Layer Info */}
                              <div style={{ flex: 1, minWidth: 0 }}>
                                 <div
                                    style={{
                                       fontSize: '13px',
                                       fontWeight: isCurrentLayer ? 600 : 500,
                                       color: isCurrentLayer ? '#1d4ed8' : '#374151',
                                       display: 'flex',
                                       alignItems: 'center',
                                       gap: 4,
                                    }}>
                                    <span>레이어 {layer.canvas_layer_id}</span>
                                    {isMyLayer && (
                                       <span
                                          style={{
                                             fontSize: '11px',
                                             padding: '2px 6px',
                                             backgroundColor: '#dbeafe',
                                             color: '#1d4ed8',
                                             borderRadius: 4,
                                             fontWeight: 500,
                                          }}>
                                          나
                                       </span>
                                    )}
                                 </div>
                                 <div
                                    style={{
                                       fontSize: '11px',
                                       color: '#6b7280',
                                       marginTop: 2,
                                       display: 'flex',
                                       alignItems: 'center',
                                       gap: 4,
                                    }}>
                                    <UserIcon />
                                    <span>{layer.user_name || `사용자 ${layer.user_id}`}</span>
                                 </div>
                              </div>

                              {/* Current Layer Indicator */}
                              {isCurrentLayer && (
                                 <div
                                    style={{
                                       width: 8,
                                       height: 8,
                                       backgroundColor: '#3b82f6',
                                       borderRadius: '50%',
                                    }}
                                 />
                              )}
                           </div>
                        );
                     })
               )}
            </div>
         )}
      </div>
   );
}
