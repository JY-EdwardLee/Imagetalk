import { create } from 'zustand'

const useDrawingStore = create((set, get) => ({
  // toolbar states
  tool: 'hand',
  strokeColor: '#ff0000',
  
  // drawing states
  isDrawing: false,
  shapes: [],
  draftShape: null,
  
  // canvas zoom/pan states
  canvasScale: 1,
  canvasX: 0,
  canvasY: 0,
  
  // history states
  history: [[]],
  historyStep: 0,
  
  // actions
  setTool: (tool) => set({ tool }),
  setStrokeColor: (color) => set({ strokeColor: color }),
  
  // strokeWidth is fixed at 4px
  strokeWidth: 4,
  
  setIsDrawing: (isDrawing) => set({ isDrawing }),
  setShapes: (shapes) => set({ shapes }),
  setDraftShape: (draftShape) => set({ draftShape }),
  
  setCanvasScale: (scale) => set({ canvasScale: scale }),
  setCanvasPosition: (x, y) => set({ canvasX: x, canvasY: y }),
  
  addToHistory: (newShapes) => {
    const { history, historyStep } = get()
    const newHistory = history.slice(0, historyStep + 1)
    newHistory.push(newShapes)
    set({
      history: newHistory,
      historyStep: newHistory.length - 1,
      shapes: newShapes,
    })
    console.log('[HISTORY:add]', { step: newHistory.length - 1, shapesCount: newShapes.length })
  },
  
  undo: () => {
    const { historyStep, history } = get()
    if (historyStep === 0) return
    const prevStep = historyStep - 1
    set({
      historyStep: prevStep,
      shapes: history[prevStep],
    })
    console.log('[UNDO]', { step: prevStep, shapes: history[prevStep] })
  },
  
  redo: () => {
    const { historyStep, history } = get()
    if (historyStep >= history.length - 1) return
    const nextStep = historyStep + 1
    set({
      historyStep: nextStep,
      shapes: history[nextStep],
    })
    console.log('[REDO]', { step: nextStep, shapes: history[nextStep] })
  },
  
  clear: () => {
    const store = get()
    const { history, historyStep } = store
    const newHistory = history.slice(0, historyStep + 1)
    newHistory.push([])
    set({
      history: newHistory,
      historyStep: newHistory.length - 1,
      shapes: [],
      draftShape: null,
    })
    console.log('[DRAW:clear]')
  },
  
  canUndo: () => get().historyStep > 0,
  canRedo: () => get().historyStep < get().history.length - 1,
}))

export default useDrawingStore
