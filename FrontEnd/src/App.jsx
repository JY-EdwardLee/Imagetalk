import {Routes, Route} from 'react-router-dom'

import './App.css'
import Login from './pages/Login'
import ChatListPage from './pages/chatlist/ChatListPage'
import PlanPage from './pages/daily/PlanPage'
import FriendPage from './pages/friend/FriendPage'
import Navbar from './components/Navbar'

function App() {

  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/chatlist" element={<ChatListPage />} />
        <Route path="/daily" element={<PlanPage />} />
        <Route path="/friend" element={<FriendPage />} />
      </Routes> 
    </>
  )
}

export default App
