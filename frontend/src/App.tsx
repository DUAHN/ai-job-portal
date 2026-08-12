import { useEffect, useState } from 'react'
import './App.css'

function App() {
  const [backendStatus, setBackendStatus] = useState('Đang kiểm tra...')

  useEffect(() => {
    fetch('http://127.0.0.1:8000/health')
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
    <main>
      <h1>AI Job Portal</h1>
      <p>Trạng thái backend: {backendStatus}</p>
    </main>
  )
}

export default App