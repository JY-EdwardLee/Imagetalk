import { useEffect, useRef, useState } from 'react';

export const useContainerSize = () => {
   const containerRef = useRef(null);
   const [size, setSize] = useState({ width: 800, height: 600 });

   useEffect(() => {
      function handleResize() {
         if (!containerRef.current) return;
         const { clientWidth, clientHeight } = containerRef.current;
         setSize({ width: clientWidth || 800, height: clientHeight || 600 });
      }
      handleResize();
      window.addEventListener('resize', handleResize);
      return () => window.removeEventListener('resize', handleResize);
   }, []);

   return { containerRef, ...size };
};
