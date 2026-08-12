import { useEffect, useState } from 'react'

function App() {
  const [backendStatus, setBackendStatus] = useState('Đang kiểm tra...')

  useEffect(() => {
    fetch(`${import.meta.env.VITE_API_URL}/health`)
      .then((response) => {
        if (!response.ok) {
          throw new Error('Backend trả về lỗi')
        }

        return response.json()
      })
      .then((data) => {
        setBackendStatus(data.status)
      })
      .catch(() => {
        setBackendStatus('Không thể kết nối backend')
      })
  }, [])

  return (
    <main className="min-h-screen bg-slate-100 p-8">
      <div className="mx-auto max-w-xl rounded-xl bg-white p-8 shadow-lg">
        <h1 className="text-3xl font-bold text-blue-700">
          AI Job Portal
        </h1>
        <p className="mt-4 text-slate-600">
          Trạng thái backend: {backendStatus}
        </p>
      </div>
    </main>
  )
}

export default App