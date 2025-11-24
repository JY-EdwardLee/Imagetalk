import { create } from 'zustand';

const useDrawingStore = create((set, get) => ({
   // toolbar states
   tool: 'hand',
   strokeColor: '#000000',

   // drawing states
   isDrawing: false,
   shapes: [],
   draftShape: null,

   // canvas zoom/pan states
   canvasScale: 1,
   canvasX: 0,
   canvasY: 0,

   // canvas image
   canvasImageUrl: null,

   // history states
   history: [[]],
   historyStep: 0,

   // comment threads
   commentThreads: [],
   activeThreadId: null,
   inlineInputThreadId: null,

   // layer states
   layers: [],
   currentLayerId: 1,
   layerVisibility: {},

   // actions
   setTool: tool => set({ tool }),
   setStrokeColor: color => set({ strokeColor: color }),
   setCanvasImageUrl: url => set({ canvasImageUrl: url }),

   // strokeWidth is fixed at 4px
   strokeWidth: 4,

   setIsDrawing: isDrawing => set({ isDrawing }),
   setShapes: shapes => set({ shapes }),
   setDraftShape: draftShape => set({ draftShape }),

   setCanvasScale: scale => set({ canvasScale: scale }),
   setCanvasPosition: (x, y) => set({ canvasX: x, canvasY: y }),

   addToHistory: newShapes => {
      const { history, historyStep } = get();
      const newHistory = history.slice(0, historyStep + 1);
      newHistory.push(newShapes);
      set({
         history: newHistory,
         historyStep: newHistory.length - 1,
         shapes: newShapes,
      });
      console.log('[HISTORY:add]', {
         step: newHistory.length - 1,
         shapesCount: newShapes.length,
      });
   },

   undo: () => {
      const { historyStep, history } = get();
      if (historyStep === 0) return;
      const prevStep = historyStep - 1;
      set({
         historyStep: prevStep,
         shapes: history[prevStep],
      });
      console.log('[UNDO]', { step: prevStep, shapes: history[prevStep] });
   },

   redo: () => {
      const { historyStep, history } = get();
      if (historyStep >= history.length - 1) return;
      const nextStep = historyStep + 1;
      set({
         historyStep: nextStep,
         shapes: history[nextStep],
      });
      console.log('[REDO]', { step: nextStep, shapes: history[nextStep] });
   },

   clear: () => {
      const store = get();
      const { history, historyStep } = store;
      const newHistory = history.slice(0, historyStep + 1);
      newHistory.push([]);
      set({
         history: newHistory,
         historyStep: newHistory.length - 1,
         shapes: [],
         draftShape: null,
      });
      console.log('[DRAW:clear]');
   },

   canUndo: () => get().historyStep > 0,
   canRedo: () => get().historyStep < get().history.length - 1,

   // comment thread actions
   addCommentThread: (arg1, arg2) => {
      const { commentThreads } = get();
      // Overload: (x, y) or (threadObject)
      let threadObj;
      if (typeof arg1 === 'object' && arg1 !== null) {
         // Full thread object path
         const obj = arg1;
         threadObj = {
            id: obj.id || `thread_${Date.now()}`,
            x: obj.x ?? 0,
            y: obj.y ?? 0,
            // keep any extra fields like layer_comment_id, creator_id, profile_image
            ...obj,
            comments: Array.isArray(obj.comments) ? obj.comments : [],
            createdAt: obj.createdAt || new Date().toISOString(),
         };
      } else {
         // Legacy path: (x, y)
         const x = arg1;
         const y = arg2;
         threadObj = {
            id: `thread_${Date.now()}`,
            x,
            y,
            comments: [],
            createdAt: new Date().toISOString(),
         };
      }

      set({
         commentThreads: [...commentThreads, threadObj],
         activeThreadId: threadObj.id,
      });
      return threadObj.id;
   },

   addComment: (threadId, payload, author = 'User') => {
      const { commentThreads } = get();
      const isObjectPayload = typeof payload === 'object' && payload !== null;
      const newComment = (() => {
         if (isObjectPayload) {
            const obj = payload;
            // Support both {content,timestamp} and legacy {text,createdAt}
            const content = obj.content ?? obj.text ?? '';
            const ts = obj.timestamp || obj.createdAt || new Date().toISOString();
            return {
               id: obj.id || `comment_${Date.now()}`,
               text: content, // keep legacy key for existing UI paths
               content, // keep new key for new UI paths
               author: obj.author ?? author ?? 'User',
               createdAt: obj.createdAt || ts,
               timestamp: ts,
               // pass-through optional fields used by UI
               profile_image: obj.profile_image,
               creator_id: obj.creator_id,
               thread_id: obj.thread_id,
            };
         }
         // Legacy path: (threadId, text, author)
         return {
            id: `comment_${Date.now()}`,
            text: String(payload ?? ''),
            content: String(payload ?? ''),
            author,
            createdAt: new Date().toISOString(),
            timestamp: new Date().toISOString(),
         };
      })();

      const updatedThreads = commentThreads.map(thread => {
         if (thread.id === threadId) {
            return {
               ...thread,
               comments: [...(thread.comments || []), newComment],
            };
         }
         return thread;
      });
      set({ commentThreads: updatedThreads });
   },

   deleteCommentThread: threadId => {
      const { commentThreads, activeThreadId } = get();
      set({
         commentThreads: commentThreads.filter(t => t.id !== threadId),
         activeThreadId: activeThreadId === threadId ? null : activeThreadId,
      });
   },

   clearCommentThreads: () =>
      set({
         commentThreads: [],
         activeThreadId: null,
         inlineInputThreadId: null,
      }),

   resetCanvasState: () =>
      set({
         tool: 'hand',
         strokeColor: '#000000',
         isDrawing: false,
         shapes: [],
         draftShape: null,
         history: [[]],
         historyStep: 0,
         canvasScale: 1,
         canvasX: 0,
         canvasY: 0,
         canvasImageUrl: null,
         commentThreads: [],
         activeThreadId: null,
         inlineInputThreadId: null,
         layers: [],
         currentLayerId: 1,
      }),

   setActiveThreadId: threadId => set({ activeThreadId: threadId }),

   setInlineInputThreadId: threadId => set({ inlineInputThreadId: threadId }),

   updateThreadPosition: (threadId, x, y) => {
      const { commentThreads } = get();
      const updatedThreads = commentThreads.map(thread => {
         if (thread.id === threadId) {
            return { ...thread, x, y };
         }
         return thread;
      });
      set({ commentThreads: updatedThreads });
   },

   deleteComment: (threadId, commentId) => {
      const { commentThreads } = get();
      const updatedThreads = commentThreads.map(thread => {
         if (thread.id === threadId) {
            return {
               ...thread,
               comments: thread.comments.filter(c => c.id !== commentId),
            };
         }
         return thread;
      });
      set({ commentThreads: updatedThreads });
   },

   updateComment: (threadId, commentId, newText, newTimestamp) => {
      const { commentThreads } = get();
      const updatedThreads = commentThreads.map(thread => {
         if (thread.id === threadId) {
            return {
               ...thread,
               comments: (thread.comments || []).map(comment => {
                  if (comment.id === commentId) {
                     const updated = {
                        ...comment,
                        text: newText,
                        content: newText,
                     };
                     if (newTimestamp) {
                        updated.timestamp = newTimestamp;
                        updated.updatedAt = newTimestamp;
                     }
                     return updated;
                  }
                  return comment;
               }),
            };
         }
         return thread;
      });
      set({ commentThreads: updatedThreads });
   },

   // layer actions
   setLayers: layers => {
      const { layerVisibility } = get();
      const newLayerVisibility = { ...layerVisibility };
      // 새로운 레이어가 추가되면 기본적으로 표시 상태로 설정
      layers.forEach(layer => {
         if (!(layer.canvas_layer_id in newLayerVisibility)) {
            newLayerVisibility[layer.canvas_layer_id] = true;
         }
      });
      const updatedState = { layers, layerVisibility: newLayerVisibility };
      set(updatedState);
   },
   setCurrentLayerId: layerId => set({ currentLayerId: layerId }),
   toggleLayerVisibility: layerId => {
      const { layerVisibility } = get();
      const newLayerVisibility = {
         ...layerVisibility,
         [layerId]: !layerVisibility[layerId],
      };
      set({ layerVisibility: newLayerVisibility });
   },
   isLayerVisible: layerId => {
      const { layerVisibility } = get();
      return layerVisibility[layerId] !== false; // 기본값은 true
   },
   findMyLayerId: userId => {
      const { layers } = get();
      const myLayer = layers.find(layer => layer.user_id === userId);
      return myLayer ? myLayer.canvas_layer_id : 1;
   },
}));

export default useDrawingStore;
