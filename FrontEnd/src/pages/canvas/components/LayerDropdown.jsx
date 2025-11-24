import React from 'react';
import saveIcon from '../../../assets/save.png';

export default function LayerDropdown({
   isMobile,
   layers,
   layerVisibility,
   currentLayerId,
   toggleLayerVisibility,
   onSaveImage,
   isSavingImage,
   onClose,
}) {
   return (
      <div style={{ width: '100%', padding: isMobile ? '8px' : '12px' }}>
         <div
            style={{
               display: 'flex',
               alignItems: 'center',
               justifyContent: 'space-between',
               marginBottom: isMobile ? '8px' : '12px',
               paddingBottom: isMobile ? '6px' : '8px',
               borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
            }}>
            <div
               style={{
                  fontSize: isMobile ? '13px' : '14px',
                  fontWeight: 600,
                  color: '#f9fafb',
                  display: 'flex',
                  alignItems: 'center',
                  gap: isMobile ? '6px' : '8px',
               }}>
               <svg
                  width={isMobile ? '16' : '18'}
                  height={isMobile ? '16' : '18'}
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2">
                  <rect x="3" y="3" width="18" height="18" rx="2" />
                  <rect x="7" y="7" width="10" height="10" rx="1" />
               </svg>
               레이어 표시
            </div>
            <button
               onClick={onClose}
               style={{
                  width: isMobile ? '20px' : '24px',
                  height: isMobile ? '20px' : '24px',
                  border: 'none',
                  background: 'none',
                  cursor: 'pointer',
                  color: '#9ca3af',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  borderRadius: '4px',
                  transition: 'all 0.2s',
               }}
               onMouseEnter={e => {
                  e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.1)';
                  e.currentTarget.style.color = '#f9fafb';
               }}
               onMouseLeave={e => {
                  e.currentTarget.style.backgroundColor = 'transparent';
                  e.currentTarget.style.color = '#9ca3af';
               }}>
               <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
               </svg>
            </button>
         </div>
         {/* 이미지 저장 버튼 - 레이어 패널 내부 */}
         {onSaveImage && (
            <div
               style={{
                  display: 'flex',
                  justifyContent: 'flex-end',
                  marginBottom: isMobile ? '8px' : '10px',
               }}>
               <button
                  type="button"
                  onClick={onSaveImage}
                  disabled={isSavingImage}
                  style={{
                     display: 'flex',
                     alignItems: 'center',
                     gap: 6,
                     padding: isMobile ? '6px 10px' : '8px 12px',
                     borderRadius: 9999,
                     border: '1px solid rgba(59, 130, 246, 0.8)',
                     background: 'rgba(37, 99, 235, 0.18)',
                     color: '#dbeafe',
                     fontSize: isMobile ? 11 : 12,
                     fontWeight: 500,
                     cursor: isSavingImage ? 'wait' : 'pointer',
                     opacity: isSavingImage ? 0.7 : 1,
                  }}>
                  <img src={saveIcon} alt="이미지 저장" style={{ width: 16, height: 16, objectFit: 'contain' }} />
                  <span>{isSavingImage ? '저장 중…' : '이미지 저장'}</span>
               </button>
            </div>
         )}
         <div style={{ maxHeight: isMobile ? '200px' : '300px', overflowY: 'auto' }}>
            {layers.length === 0 ? (
               <div
                  style={{
                     padding: isMobile ? '16px' : '20px',
                     textAlign: 'center',
                     color: '#9ca3af',
                     fontSize: isMobile ? '12px' : '13px',
                  }}>
                  레이어가 없습니다
               </div>
            ) : (
               layers
                  .sort((a, b) => b.canvas_layer_id - a.canvas_layer_id)
                  .map(layer => {
                     const isVisible = layerVisibility[layer.canvas_layer_id] !== false;
                     const isCurrentLayer = layer.canvas_layer_id === currentLayerId;

                     return (
                        <div
                           key={layer.canvas_layer_id}
                           style={{
                              padding: isMobile ? '8px 10px' : '10px 12px',
                              display: 'flex',
                              alignItems: 'center',
                              gap: isMobile ? '6px' : '8px',
                              cursor: 'pointer',
                              transition: 'background 0.2s',
                              backgroundColor: isCurrentLayer ? 'rgba(59, 130, 246, 0.2)' : 'transparent',
                              borderRadius: '6px',
                              marginBottom: '4px',
                           }}
                           onClick={() => toggleLayerVisibility(layer.canvas_layer_id)}
                           onMouseEnter={e => {
                              if (!isCurrentLayer) {
                                 e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.05)';
                              }
                           }}
                           onMouseLeave={e => {
                              if (!isCurrentLayer) {
                                 e.currentTarget.style.backgroundColor = 'transparent';
                              }
                           }}>
                           <button
                              onClick={e => {
                                 e.stopPropagation();
                                 toggleLayerVisibility(layer.canvas_layer_id);
                              }}
                              style={{
                                 width: '20px',
                                 height: '20px',
                                 border: 'none',
                                 background: 'none',
                                 cursor: 'pointer',
                                 color: isVisible ? '#f9fafb' : '#6b7280',
                                 display: 'flex',
                                 alignItems: 'center',
                                 justifyContent: 'center',
                              }}>
                              {isVisible ? (
                                 <svg
                                    width="16"
                                    height="16"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="2">
                                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                                    <circle cx="12" cy="12" r="3" />
                                 </svg>
                              ) : (
                                 <svg
                                    width="16"
                                    height="16"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="2">
                                    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
                                    <line x1="1" y1="1" x2="23" y2="23" />
                                 </svg>
                              )}
                           </button>
                           <div style={{ flex: 1, minWidth: 0 }}>
                              <div
                                 style={{
                                    fontSize: isMobile ? '12px' : '13px',
                                    fontWeight: isCurrentLayer ? 600 : 500,
                                    color: isCurrentLayer ? '#60a5fa' : '#f9fafb',
                                    whiteSpace: 'nowrap',
                                    overflow: 'hidden',
                                    textOverflow: 'ellipsis',
                                 }}>
                                 {layer.layer_name || `사용자 ${layer.user_id}`}
                              </div>
                              {isCurrentLayer && (
                                 <div
                                    style={{
                                       fontSize: isMobile ? '10px' : '11px',
                                       color: '#60a5fa',
                                       marginTop: '2px',
                                    }}>
                                    현재 레이어
                                 </div>
                              )}
                           </div>
                        </div>
                     );
                  })
            )}
         </div>
      </div>
   );
}
