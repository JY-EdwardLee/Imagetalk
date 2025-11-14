import React, { useState, useEffect } from 'react';
import commentBubbleIcon from '../../assets/comment_bubble.png';
import bookmarkIcon from '../../assets/bookmark.png';
import bookmarkedIcon from '../../assets/bookmarked.png';
import saveIcon from '../../assets/save.png';

const ToolButton = ({ active, onClick, children, title, style = {}, size = 44 }) => (
   <button
      onClick={onClick}
      title={title}
      style={{
         width: size,
         height: size,
         display: 'flex',
         alignItems: 'center',
         justifyContent: 'center',
         border: 'none',
         borderRadius: 8,
         backgroundColor: active ? '#3b82f6' : '#f3f4f6',
         color: active ? '#fff' : '#374151',
         cursor: 'pointer',
         transition: 'all 0.2s',
         ...style,
      }}
      onMouseEnter={e => {
         if (!active) e.currentTarget.style.backgroundColor = '#e5e7eb';
      }}
      onMouseLeave={e => {
         if (!active) e.currentTarget.style.backgroundColor = '#f3f4f6';
      }}>
      {children}
   </button>
);

const KebabIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
      <circle cx="12" cy="5" r="1.5" />
      <circle cx="12" cy="12" r="1.5" />
      <circle cx="12" cy="19" r="1.5" />
   </svg>
);

const HandIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M18 11V6a2 2 0 0 0-2-2v0a2 2 0 0 0-2 2v0" />
      <path d="M14 10V4a2 2 0 0 0-2-2v0a2 2 0 0 0-2 2v2" />
      <path d="M10 10.5V6a2 2 0 0 0-2-2v0a2 2 0 0 0-2 2v8" />
      <path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15" />
   </svg>
);

const SelectIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z" />
   </svg>
);

const PenIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M12 19l7-7 3 3-7 7-3-3z" />
      <path d="M18 13l-1.5-7.5L2 2l3.5 14.5L13 18l5-5z" />
      <path d="M2 2l7.586 7.586" />
   </svg>
);

const RectIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="3" width="18" height="18" rx="2" />
   </svg>
);

const CircleIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="10" />
   </svg>
);

const EraserIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M20 20H7L3 16l10-10 7 7-4 4" />
      <path d="M13 13l-4 4" />
   </svg>
);

const TrashIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M3 6h18" />
      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />
      <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
   </svg>
);

// Undo/Redo 아이콘 - 현재 비활성화
const UndoIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M3 7v6h6" />
      <path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13" />
   </svg>
);

const RedoIcon = () => (
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 7v6h-6" />
      <path d="M3 17a9 9 0 0 1 9-9 9 9 0 0 1 6 2.3l3 2.7" />
   </svg>
);

const CommentIcon = ({ size = 20 }) => (
   <img
      src={commentBubbleIcon}
      alt="Comment tool"
      style={{ width: size, height: size, objectFit: 'contain', pointerEvents: 'none' }}
   />
);

// const LayerIcon = () => (
//   <svg
//     width="20"
//     height="20"
//     viewBox="0 0 24 24"
//     fill="none"
//     stroke="currentColor"
//     strokeWidth="2"
//   >
//     <rect x="3" y="3" width="18" height="18" rx="2" />
//     <rect x="7" y="7" width="10" height="10" rx="1" />
//   </svg>
// );

export default function DrawingToolbar({
   tool,
   onToolChange,
   strokeColor,
   onStrokeColorChange,
   onLayerToggle,
   showLayerPanel,
   onSaveImage,
   isSavingImage,
   onToggleBookmark,
   isBookmarked,
   isBookmarkLoading,
   getContainerRect,
   // Undo/Redo props - 현재 비활성화
   // onUndo,
   // onRedo,
   // canUndo,
   // canRedo,
   // onLayerToggle,
   // showLayerPanel,
}) {
   const [isMobile, setIsMobile] = useState(window.innerWidth < 768);
   const [showDrawMenu, setShowDrawMenu] = useState(false);
   const [showNavMenu, setShowNavMenu] = useState(false);
   const [showKebabMenu, setShowKebabMenu] = useState(false);

   useEffect(() => {
      const handleResize = () => {
         setIsMobile(window.innerWidth < 768);
      };
      window.addEventListener('resize', handleResize);
      return () => window.removeEventListener('resize', handleResize);
   }, []);

   useEffect(() => {
      const handleClickOutside = e => {
         if (showDrawMenu && !e.target.closest('.draw-menu-container')) {
            setShowDrawMenu(false);
         }
         if (showNavMenu && !e.target.closest('.nav-menu-container')) {
            setShowNavMenu(false);
         }
         if (showKebabMenu && !e.target.closest('.kebab-menu-container')) {
            setShowKebabMenu(false);
         }
      };
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
   }, [showDrawMenu, showNavMenu, showKebabMenu]);

   const buttonSize = isMobile ? 36 : 44;
   const padding = isMobile ? '8px 12px' : '12px 16px';
   const gap = isMobile ? 6 : 8;

   const drawingTools = ['pen', 'rect', 'circle'];
   const isDrawingTool = drawingTools.includes(tool);

   const navTools = ['hand', 'select'];
   const isNavTool = navTools.includes(tool);

   const getDrawingToolIcon = () => {
      if (tool === 'pen') return <PenIcon />;
      if (tool === 'rect') return <RectIcon />;
      if (tool === 'circle') return <CircleIcon />;
      return <PenIcon />;
   };

   const getNavToolIcon = () => {
      if (tool === 'hand') return <HandIcon />;
      if (tool === 'select') return <SelectIcon />;
      return <HandIcon />;
   };

   return (
      <div
         style={{
            position: 'absolute',
            bottom: isMobile ? 10 : 20,
            left: '50%',
            transform: 'translateX(-50%)',
            padding: padding,
            backgroundColor: '#fff',
            borderRadius: isMobile ? 12 : 16,
            boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
            display: 'flex',
            gap: gap,
            alignItems: 'center',
            flexWrap: 'wrap',
            justifyContent: 'center',
            zIndex: 1000,
            maxWidth: isMobile ? 'calc(100vw - 20px)' : 'auto',
         }}>
         <div className="nav-menu-container" style={{ position: 'relative' }}>
            <ToolButton
               active={isNavTool}
               onClick={() => setShowNavMenu(!showNavMenu)}
               title="Navigation Tools"
               size={buttonSize}>
               {getNavToolIcon()}
            </ToolButton>
            {showNavMenu && (
               <div
                  className="nav-menu-container"
                  style={{
                     position: 'absolute',
                     bottom: '100%',
                     left: 0,
                     marginBottom: 8,
                     backgroundColor: '#fff',
                     borderRadius: 8,
                     boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
                     padding: 4,
                     display: 'flex',
                     flexDirection: 'column',
                     gap: 4,
                  }}>
                  <ToolButton
                     active={tool === 'hand'}
                     onClick={() => {
                        onToolChange('hand');
                        setShowNavMenu(false);
                     }}
                     title="Hand (Pan)"
                     size={buttonSize}>
                     <HandIcon />
                  </ToolButton>
                  <ToolButton
                     active={tool === 'select'}
                     onClick={() => {
                        onToolChange('select');
                        setShowNavMenu(false);
                     }}
                     title="Select"
                     size={buttonSize}>
                     <SelectIcon />
                  </ToolButton>
               </div>
            )}
         </div>

         {isMobile ? (
            <div className="draw-menu-container" style={{ position: 'relative' }}>
               <ToolButton
                  active={isDrawingTool}
                  onClick={() => setShowDrawMenu(!showDrawMenu)}
                  title="Draw Tools"
                  size={buttonSize}>
                  {getDrawingToolIcon()}
               </ToolButton>
               {showDrawMenu && (
                  <div
                     className="draw-menu-container"
                     style={{
                        position: 'absolute',
                        bottom: '100%',
                        left: 0,
                        marginBottom: 8,
                        backgroundColor: '#fff',
                        borderRadius: 8,
                        boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
                        padding: 4,
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 4,
                     }}>
                     <ToolButton
                        active={tool === 'pen'}
                        onClick={() => {
                           onToolChange('pen');
                           setShowDrawMenu(false);
                        }}
                        title="Pen"
                        size={buttonSize}>
                        <PenIcon />
                     </ToolButton>
                     <ToolButton
                        active={tool === 'rect'}
                        onClick={() => {
                           onToolChange('rect');
                           setShowDrawMenu(false);
                        }}
                        title="Rectangle"
                        size={buttonSize}>
                        <RectIcon />
                     </ToolButton>
                     <ToolButton
                        active={tool === 'circle'}
                        onClick={() => {
                           onToolChange('circle');
                           setShowDrawMenu(false);
                        }}
                        title="Circle"
                        size={buttonSize}>
                        <CircleIcon />
                     </ToolButton>
                  </div>
               )}
            </div>
         ) : (
            <>
               <ToolButton active={tool === 'pen'} onClick={() => onToolChange('pen')} title="Pen" size={buttonSize}>
                  <PenIcon />
               </ToolButton>

               <ToolButton
                  active={tool === 'rect'}
                  onClick={() => onToolChange('rect')}
                  title="Rectangle"
                  size={buttonSize}>
                  <RectIcon />
               </ToolButton>

               <ToolButton
                  active={tool === 'circle'}
                  onClick={() => onToolChange('circle')}
                  title="Circle"
                  size={buttonSize}>
                  <CircleIcon />
               </ToolButton>
            </>
         )}

         <ToolButton active={tool === 'eraser'} onClick={() => onToolChange('eraser')} title="Eraser" size={buttonSize}>
            <EraserIcon />
         </ToolButton>

         <ToolButton
            active={tool === 'comment'}
            onClick={() => onToolChange('comment')}
            title="Comment"
            size={buttonSize}>
            <CommentIcon />
         </ToolButton>

         {/* <ToolButton
        active={showLayerPanel}
        onClick={onLayerToggle}
        title="Layers"
        size={buttonSize}
      >
        <LayerIcon />
      </ToolButton> */}

         {!isMobile && (
            <div
               style={{
                  width: 1,
                  height: 32,
                  backgroundColor: '#e5e7eb',
                  margin: '0 4px',
               }}
            />
         )}

         <div style={{ position: 'relative' }}>
            <input
               type="color"
               value={strokeColor}
               onChange={e => onStrokeColorChange(e.target.value)}
               disabled={tool === 'eraser' || tool === 'comment'}
               title="Color"
               style={{
                  width: buttonSize,
                  height: buttonSize,
                  border: 'none',
                  borderRadius: 8,
                  cursor: tool === 'eraser' ? 'not-allowed' : 'pointer',
                  opacity: tool === 'eraser' || tool === 'comment' ? 0.5 : 1,
               }}
            />
         </div>

         {!isMobile && (
            <div
               style={{
                  width: 1,
                  height: 32,
                  backgroundColor: '#e5e7eb',
                  margin: '0 4px',
               }}
            />
         )}

         {/* Kebab menu for 기타 액션들 (레이어 / 북마크 / 저장) */}
         <div className="kebab-menu-container" style={{ position: 'relative' }}>
            <ToolButton
               active={showKebabMenu}
               onClick={() => setShowKebabMenu(!showKebabMenu)}
               title="More actions"
               size={buttonSize}
               style={{ backgroundColor: '#f3f4f6' }}>
               <KebabIcon />
            </ToolButton>
            {showKebabMenu && (
               <div
                  className="kebab-menu-container"
                  style={{
                     position: 'absolute',
                     bottom: '100%',
                     right: 0,
                     marginBottom: 8,
                     backgroundColor: '#fff',
                     borderRadius: 8,
                     boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
                     padding: 6,
                     minWidth: 160,
                     display: 'flex',
                     flexDirection: 'column',
                     gap: 4,
                  }}>
                  {onLayerToggle && (
                     <button
                        type="button"
                        onClick={e => {
                           let panelPos = null;
                           if (typeof getContainerRect === 'function') {
                              const containerRect = getContainerRect();
                              if (containerRect) {
                                 // 케밥 드롭다운 패널 요소 자체의 위치를 기준으로 레이어 패널 위치 계산
                                 const menuEl = e.currentTarget.closest('.kebab-menu-container');
                                 const menuRect = menuEl?.getBoundingClientRect();
                                 const panelWidth = isMobile ? 220 : 260;
                                 const panelHeight = isMobile ? 220 : 320;

                                 let x = menuRect ? menuRect.left - containerRect.left : 20;
                                 let y = menuRect ? menuRect.top - containerRect.top : 20;

                                 // 화면 밖으로 나가지 않도록 클램프
                                 x = Math.max(8, Math.min(containerRect.width - panelWidth - 8, x));
                                 y = Math.max(8, Math.min(containerRect.height - panelHeight - 8, y));

                                 panelPos = { x, y };
                              }
                           }

                           onLayerToggle(panelPos);
                           setShowKebabMenu(false);
                        }}
                        style={{
                           display: 'flex',
                           alignItems: 'center',
                           gap: 8,
                           padding: '6px 8px',
                           borderRadius: 6,
                           border: 'none',
                           background: 'transparent',
                           cursor: 'pointer',
                           fontSize: 13,
                           color: '#111827',
                           textAlign: 'left',
                        }}>
                        <svg
                           width="18"
                           height="18"
                           viewBox="0 0 24 24"
                           fill="none"
                           stroke="currentColor"
                           strokeWidth="2">
                           <rect x="3" y="3" width="18" height="18" rx="2" />
                           <rect x="7" y="7" width="10" height="10" rx="1" />
                        </svg>
                        <span>{showLayerPanel ? '레이어 패널 닫기' : '레이어 패널 열기'}</span>
                     </button>
                  )}

                  {onToggleBookmark && (
                     <button
                        type="button"
                        onClick={() => {
                           if (isBookmarkLoading) return;
                           onToggleBookmark();
                           setShowKebabMenu(false);
                        }}
                        disabled={isBookmarkLoading}
                        style={{
                           display: 'flex',
                           alignItems: 'center',
                           gap: 8,
                           padding: '6px 8px',
                           borderRadius: 6,
                           border: 'none',
                           background: 'transparent',
                           cursor: isBookmarkLoading ? 'not-allowed' : 'pointer',
                           fontSize: 13,
                           color: isBookmarked ? '#1d4ed8' : '#111827',
                           textAlign: 'left',
                        }}>
                        <img
                           src={isBookmarked ? bookmarkedIcon : bookmarkIcon}
                           alt={isBookmarked ? '북마크 해제' : '북마크 추가'}
                           style={{ width: 16, height: 16, objectFit: 'contain' }}
                        />
                        <span>{isBookmarked ? '북마크 해제' : '북마크 추가'}</span>
                     </button>
                  )}

                  {onSaveImage && (
                     <button
                        type="button"
                        onClick={() => {
                           if (isSavingImage) return;
                           onSaveImage();
                           setShowKebabMenu(false);
                        }}
                        disabled={isSavingImage}
                        style={{
                           display: 'flex',
                           alignItems: 'center',
                           gap: 8,
                           padding: '6px 8px',
                           borderRadius: 6,
                           border: 'none',
                           background: 'transparent',
                           cursor: isSavingImage ? 'wait' : 'pointer',
                           fontSize: 13,
                           color: '#111827',
                           textAlign: 'left',
                        }}>
                        <img src={saveIcon} alt="이미지 저장" style={{ width: 16, height: 16, objectFit: 'contain' }} />
                        <span>{isSavingImage ? '저장 중…' : '이미지 저장'}</span>
                     </button>
                  )}
               </div>
            )}
         </div>

         {/* Undo/Redo 버튼 - 현재 비활성화
         <ToolButton
            active={false}
            onClick={onUndo}
            title="Undo"
            size={buttonSize}
            style={{
               opacity: canUndo ? 1 : 0.3,
               cursor: canUndo ? 'pointer' : 'not-allowed',
            }}>
            <UndoIcon />
         </ToolButton>

         <ToolButton
            active={false}
            onClick={onRedo}
            title="Redo"
            size={buttonSize}
            style={{
               opacity: canRedo ? 1 : 0.3,
               cursor: canRedo ? 'pointer' : 'not-allowed',
            }}>
            <RedoIcon />
         </ToolButton>
         */}
      </div>
   );
}
