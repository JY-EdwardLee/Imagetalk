// 캔버스 관련 유틸리티 함수들

export const normalizeRect = (r) => {
   const x = r.width < 0 ? r.x + r.width : r.x;
   const y = r.height < 0 ? r.y + r.height : r.y;
   const width = r.width;
   const height = r.height;
   return { x, y, width, height };
};

export const toPoints = (pts) => {
   if (!Array.isArray(pts)) return [];
   const arr = [];
   for (const p of pts) {
      if (!p || typeof p !== 'object') continue;
      const x = Number(p?.x);
      const y = Number(p?.y);
      if (Number.isFinite(x) && Number.isFinite(y)) {
         arr.push(x, y);
      }
   }
   return arr;
};

export const createLineShape = (obj, stroke) => {
   return {
      id: `line_${obj.canvas_layer_object_id}`,
      type: 'line',
      tool: 'pen',
      points: Array.isArray(obj?.points) ? toPoints(obj.points) : [],
      stroke,
      strokeWidth: 4,
      tension: 0,
      lineCap: 'round',
      lineJoin: 'round',
      globalCompositeOperation: 'source-over',
      layerId: obj.canvas_layer_id, // 레이어 ID 추가
   };
};

export const createRectShape = (obj, stroke) => {
   return {
      id: `rect_${obj.canvas_layer_object_id}`,
      type: 'rect',
      x: Number(obj?.x) || 0,
      y: Number(obj?.y) || 0,
      width: Number(obj?.width) || 0,
      height: Number(obj?.height) || 0,
      stroke,
      strokeWidth: 4,
      layerId: obj.canvas_layer_id, // 레이어 ID 추가
   };
};

export const createCircleShape = (obj, stroke) => {
   return {
      id: `circle_${obj.canvas_layer_object_id}`,
      type: 'circle',
      x: Number(obj?.x) || 0,
      y: Number(obj?.y) || 0,
      radius: Number(obj?.radius) || 0,
      stroke,
      strokeWidth: 4,
      layerId: obj.canvas_layer_id, // 레이어 ID 추가
   };
};

export const mapLayersToShapes = (data) => {
   const shapesFromLayers = [];
   
   // data가 없거나 유효하지 않은 경우 빈 배열 반환
   if (!data || typeof data !== 'object') {
      console.warn('[mapLayersToShapes] Invalid data:', data);
      return shapesFromLayers;
   }
   
   const layers = Array.isArray(data?.layers) ? data.layers : [];
   
   for (const layer of layers) {
      const objs = Array.isArray(layer?.objects) ? layer.objects : [];
      // sort by z_index asc
      objs.sort((a, b) => Number(a?.z_index || 0) - Number(b?.z_index || 0));
      
      for (const obj of objs) {
         const type = String(obj?.object_type || '').toUpperCase();
         const stroke = obj?.stroke || '#ff0000';
         
         if (type === 'LINE' || type === 'PEN') {
            shapesFromLayers.push(createLineShape(obj, stroke));
         } else if (type === 'RECTANGLE') {
            shapesFromLayers.push(createRectShape(obj, stroke));
         } else if (type === 'CIRCLE') {
            shapesFromLayers.push(createCircleShape(obj, stroke));
         }
      }
   }
   
   return shapesFromLayers;
};
