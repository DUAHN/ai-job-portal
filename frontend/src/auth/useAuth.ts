import { useContext } from 'react'

import { AuthContext } from './AuthContext'

// Lấy trạng thái đăng nhập. Chỉ dùng được bên trong AuthProvider.
export function useAuth() {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuth phải được dùng bên trong AuthProvider')
  }

  return context
}
