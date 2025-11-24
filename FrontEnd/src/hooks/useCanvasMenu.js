import { useEffect, useState, useCallback } from 'react';

/**
 * 모바일/데스크톱 메뉴 UX를 담당하는 커스텀 훅
 * - 반응형 상태(isMobile)
 * - 모바일 메뉴/레이어 드롭다운 토글
 * - 화면 사이즈 변화 및 외부 클릭에 따른 자동 열림/닫힘 처리
 */
export default function useCanvasMenu() {
   const [showLayerDropdown, setShowLayerDropdown] = useState(false);
   const [isMobile, setIsMobile] = useState(false);
   const [showMobileMenu, setShowMobileMenu] = useState(false);

   // 화면 크기 감지
   useEffect(() => {
      const checkMobile = () => {
         const wasMobile = isMobile;
         const nowMobile = window.innerWidth <= 768;
         setIsMobile(nowMobile);

         if (wasMobile !== nowMobile) {
            setShowMobileMenu(false);
            setShowLayerDropdown(false);
         }
      };

      checkMobile();
      window.addEventListener('resize', checkMobile);
      return () => window.removeEventListener('resize', checkMobile);
   }, [isMobile]);

   // 모바일 메뉴 외부 클릭 시 닫기
   useEffect(() => {
      const handleClickOutside = event => {
         if (showMobileMenu && isMobile && !showLayerDropdown) {
            const actionArea = document.querySelector('.actionArea');
            if (actionArea && !actionArea.contains(event.target)) {
               setShowMobileMenu(false);
            }
         }
      };
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
   }, [showMobileMenu, isMobile, showLayerDropdown]);

   // 캔버스 밖 클릭 시 모바일 메뉴 열기
   useEffect(() => {
      const handleCanvasOutsideClick = event => {
         if (isMobile && !showMobileMenu && !showLayerDropdown) {
            const stageContainer = document.querySelector('.konvajs-content');
            const actionArea = document.querySelector('.actionArea');

            if (
               stageContainer &&
               actionArea &&
               !stageContainer.contains(event.target) &&
               !actionArea.contains(event.target)
            ) {
               setShowMobileMenu(true);
            }
         }
      };
      document.addEventListener('mousedown', handleCanvasOutsideClick);
      return () => document.removeEventListener('mousedown', handleCanvasOutsideClick);
   }, [isMobile, showMobileMenu, showLayerDropdown]);

   const closeMenus = useCallback(() => {
      setShowMobileMenu(false);
      setShowLayerDropdown(false);
   }, []);

   const toggleLayerDropdown = useCallback(() => {
      setShowLayerDropdown(prev => !prev);
   }, []);

   const toggleMobileMenu = useCallback(() => {
      setShowMobileMenu(prev => !prev);
   }, []);

   return {
      isMobile,
      showMobileMenu,
      showLayerDropdown,
      setShowLayerDropdown,
      setShowMobileMenu,
      toggleLayerDropdown,
      toggleMobileMenu,
      closeMenus,
   };
}
