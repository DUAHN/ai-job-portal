import { createContext } from 'react'

export type CurrentUser = {
  id: number
  email: string
  role: string
  is_active: boolean
}

export type AuthContextValue = {
  token: string | null
  currentUser: CurrentUser | null
  // Đang kiểm tra token lưu trong localStorage khi mở trang.
  isLoadingUser: boolean
  login: (email: string, password: string) => Promise<void>
  register: (
    email: string,
    password: string,
    role: 'candidate' | 'employer',
  ) => Promise<void>
  logout: () => void
}

// Context chứa trạng thái đăng nhập dùng chung cho toàn bộ ứng dụng.
export const AuthContext = createContext<AuthContextValue | null>(null)

export const TOKEN_STORAGE_KEY = 'access_token'

export const roleLabels: Record<string, string> = {
  candidate: 'Ứng viên',
  employer: 'Nhà tuyển dụng',
  admin: 'Quản trị viên',
}
