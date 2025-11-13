import React from 'react';
import saveIcon from '../../../assets/save.png';
import bookmarkIcon from '../../../assets/bookmark.png';
import LayerDropdown from './LayerDropdown';

export default function ActionMenu({
   styles,
   isMobile,
   showMobileMenu,
   showLayerDropdown,
   onOpenLayerDropdown,
   onCloseLayerDropdown,
   onCloseMobileMenu,
   onSaveImage,
   isSavingImage,
   onToggleBookmark,
   isBookmarked,
   isBookmarkLoading,
   layers,
   layerVisibility,
   currentLayerId,
   toggleLayerVisibility,
}) {
   const actionAreaClassName = `${styles.actionArea} ${showLayerDropdown ? styles.layerViewMode : ''} ${
      isMobile && !showMobileMenu && !showLayerDropdown ? styles.mobileCollapsed : ''
   }`;
   const actionButtonsClassName = `${styles.actionButtons} ${showLayerDropdown ? styles.layerExpanded : ''} ${
      isMobile && !showMobileMenu ? styles.mobileHidden : ''
   }`;

   return (
      <div className={actionAreaClassName}>
         <div className={styles.hoverZone} />
         <div className={actionButtonsClassName}>
            {!isMobile || showMobileMenu ? (
               showLayerDropdown ? (
                  <LayerDropdown
                     isMobile={isMobile}
                     layers={layers}
                     layerVisibility={layerVisibility}
                     currentLayerId={currentLayerId}
                     toggleLayerVisibility={toggleLayerVisibility}
                     onClose={onCloseLayerDropdown}
                  />
               ) : (
                  <>
                     <button
                        type="button"
                        className={styles.actionButton}
                        onClick={onSaveImage}
                        disabled={isSavingImage}
                        style={{
                           opacity: isSavingImage ? 0.6 : 1,
                           cursor: isSavingImage ? 'wait' : 'pointer',
                        }}>
                        <img src={saveIcon} alt="이미지 저장" className={styles.actionIcon} />
                        <span className={styles.actionLabel}>{isSavingImage ? '저장 중…' : '이미지 저장'}</span>
                     </button>
                     <button
                        type="button"
                        className={styles.actionButton}
                        onClick={onToggleBookmark}
                        disabled={isBookmarkLoading || !onToggleBookmark}
                        aria-pressed={Boolean(isBookmarked)}
                        style={{
                           opacity: isBookmarkLoading || !onToggleBookmark ? 0.6 : 1,
                           cursor: isBookmarkLoading || !onToggleBookmark ? 'not-allowed' : 'pointer',
                        }}>
                        <img
                           src={bookmarkIcon}
                           alt={isBookmarked ? '북마크 해제' : '북마크 추가'}
                           className={styles.actionIcon}
                        />
                        <span className={styles.actionLabel}>{isBookmarked ? '북마크 해제' : '북마크 추가'}</span>
                     </button>
                     <button type="button" className={styles.actionButton} onClick={onOpenLayerDropdown}>
                        <svg
                           width="20"
                           height="20"
                           viewBox="0 0 24 24"
                           fill="none"
                           stroke="currentColor"
                           strokeWidth="2"
                           style={{ color: '#f9fafb' }}>
                           <rect x="3" y="3" width="18" height="18" rx="2" />
                           <rect x="7" y="7" width="10" height="10" rx="1" />
                        </svg>
                        <span className={styles.actionLabel}>레이어</span>
                     </button>
                     {isMobile && (
                        <button
                           type="button"
                           className={styles.actionButton}
                           onClick={onCloseMobileMenu}
                           style={{
                              background: 'rgba(239, 68, 68, 0.2)',
                              border: '1px solid rgba(239, 68, 68, 0.3)',
                           }}>
                           <svg
                              width="16"
                              height="16"
                              viewBox="0 0 24 24"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="2"
                              style={{ color: '#f87171' }}>
                              <line x1="18" y1="6" x2="6" y2="18" />
                              <line x1="6" y1="6" x2="18" y2="18" />
                           </svg>
                           <span className={styles.actionLabel}>닫기</span>
                        </button>
                     )}
                  </>
               )
            ) : null}
         </div>
      </div>
   );
}
