import { create } from 'zustand';

// 세션 스토리지에서 레이어 표시 상태 로드
const loadLayerVisibilityFromSession = () => {
   try {
      const saved = sessionStorage.getItem('layerVisibility');
      return saved ? JSON.parse(saved) : {};
   } catch (error) {
      console.warn('Failed to load layer visibility from session:', error);
      return {};
   }
};

// 세션 스토리지에 레이어 표시 상태 저장
const saveLayerVisibilityToSession = (visibility) => {
   try {
      sessionStorage.setItem('layerVisibility', JSON.stringify(visibility));
   } catch (error) {
      console.warn('Failed to save layer visibility to session:', error);
   }
};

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
   layerVisibility: loadLayerVisibilityFromSession(), // 세션 스토리지에서 초기 상태 로드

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
      console.log('[HISTORY:add]', { step: newHistory.length - 1, shapesCount: newShapes.length });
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
   addCommentThread: (x, y) => {
      const { commentThreads } = get();
      const newThread = {
         id: `thread_${Date.now()}`,
         x,
         y,
         comments: [],
         createdAt: new Date().toISOString(),
      };
      set({
         commentThreads: [...commentThreads, newThread],
         activeThreadId: newThread.id,
      });
      return newThread.id;
   },

   addComment: (threadId, text, author = 'User') => {
      const { commentThreads } = get();
      const updatedThreads = commentThreads.map(thread => {
         if (thread.id === threadId) {
            return {
               ...thread,
               comments: [
                  ...thread.comments,
                  {
                     id: `comment_${Date.now()}`,
                     text,
                     author,
                     createdAt: new Date().toISOString(),
                  },
               ],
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

   updateComment: (threadId, commentId, newText) => {
      const { commentThreads } = get();
      const updatedThreads = commentThreads.map(thread => {
         if (thread.id === threadId) {
            return {
               ...thread,
               comments: thread.comments.map(comment => {
                  if (comment.id === commentId) {
                     return { ...comment, text: newText };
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
      saveLayerVisibilityToSession(newLayerVisibility); // 세션에 저장
   },
   setCurrentLayerId: layerId => set({ currentLayerId: layerId }),
   toggleLayerVisibility: layerId => {
      const { layerVisibility } = get();
      const newLayerVisibility = {
         ...layerVisibility,
         [layerId]: !layerVisibility[layerId]
      };
      set({ layerVisibility: newLayerVisibility });
      saveLayerVisibilityToSession(newLayerVisibility); // 세션에 저장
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
