import { useEffect, useState } from 'react';

export const useHTMLImage = (src) => {
   const [img, setImg] = useState(null);
   useEffect(() => {
      if (!src) return;
      const image = new window.Image();
      image.onload = () => setImg(image);
      image.onerror = () => {
         console.warn('Failed to load image:', src);
         setImg(null);
      };
      image.src = src;
   }, [src]);
   return img;
};
