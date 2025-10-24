import './App.css'
import Login from './pages/login/Login.jsx'
import GoogleCallback from './pages/login/GoogleCallback.jsx'
import KonvaTest from './pages/canvas/KonvaTest.jsx'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

function App() {

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/google/redirect" element={<GoogleCallback />} />
        <Route path="/konva-test" element={<KonvaTest />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
