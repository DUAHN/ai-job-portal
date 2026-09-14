import { useEffect, useState } from 'react'

import { apiFetch } from '../lib/api'

type HealthResponse = {
  status: string
  service: string
}

type ConnectionState = 'checking' | 'online' | 'offline'

// Hiển thị tình trạng kết nối tới backend để dễ phát hiện lỗi khi chạy local.
function BackendStatus() {
  const [state, setState] = useState<ConnectionState>('checking')

  useEffect(() => {
    let isCancelled = false

    apiFetch<HealthResponse>('/health')
      .then(() => {
        if (!isCancelled) {
          setState('online')
        }
      })
      .catch(() => {
        if (!isCancelled) {
          setState('offline')
        }
      })

    return () => {
      isCancelled = true
    }
  }, [])

  if (state === 'checking') {
    return (
      <p className="rounded-xl bg-white px-4 py-3 text-sm text-slate-500 shadow">
        Đang kiểm tra kết nối backend...
      </p>
    )
  }

  if (state === 'offline') {
    return (
      <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
        Không thể kết nối backend. Hãy kiểm tra backend đã chạy chưa và biến
        VITE_API_URL trong frontend/.env.local.
      </p>
    )
  }

  return (
    <p className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
      Đã kết nối backend.
    </p>
  )
}

export default BackendStatus
