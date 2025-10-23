import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../../store/auth.js'

export default function GoogleCallback() {
  const navigate = useNavigate()
  const [status, setStatus] = useState('')
  const setLoading = useAuthStore(s => s.setLoading)
  const setAuthenticated = useAuthStore(s => s.setAuthenticated)
  const setUser = useAuthStore(s => s.setUser)
  const redirectPath = useAuthStore(s => s.redirectPath)

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const code = params.get('code')
    const returnedState = params.get('state')
    const storedState = sessionStorage.getItem('oauth_state_google')

    if (!code) {
      setLoading(false)
      setStatus('no_code')
      return
    }

    if (!returnedState || !storedState || returnedState !== storedState) {
      setLoading(false)
      setStatus('state_mismatch')
      return
    }
    setAuthenticated(true)
    setUser(null)
    setLoading(false)
    setStatus('ok')
  }, [setAuthenticated, setLoading, setUser])

  useEffect(() => {
    if (status === 'state_mismatch' || status === 'no_code') {
      const t = setTimeout(() => navigate('/login', { replace: true }), 1500)
      return () => clearTimeout(t)
    }
    if (status === 'ok') {
      const t = setTimeout(() => navigate(redirectPath || '/', { replace: true }), 800)
      return () => clearTimeout(t)
    }
  }, [status, navigate, redirectPath])

  if (status === 'ok') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">Google 인증 완료</div>
          <div className="mt-2 text-sm text-gray-600">다음 단계로 진행 중...</div>
        </div>
      </div>
    )
  }

  if (status === 'state_mismatch') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">인증 오류</div>
          <div className="mt-2 text-sm text-red-500">상태 값이 일치하지 않습니다.</div>
        </div>
      </div>
    )
  }

  if (status === 'no_code') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
          <div className="text-lg font-semibold">인증 오류</div>
          <div className="mt-2 text-sm text-red-500">코드가 없습니다.</div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-100">
      <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white text-center">
        <div className="text-lg font-semibold">처리 중...</div>
      </div>
    </div>
  )
}
