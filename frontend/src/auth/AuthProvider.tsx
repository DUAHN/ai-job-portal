import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { apiFetch } from '../lib/api'
import {
  AuthContext,
  TOKEN_STORAGE_KEY,
  type AuthContextValue,
  type CurrentUser,
} from './AuthContext'

type TokenResponse = {
  access_token: string
  token_type: string
}

// Quản lý token và thông tin tài khoản đang đăng nhập cho toàn ứng dụng.
function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY),
  )
  const [currentUser, setCurrentUser] = useState<CurrentUser | null>(null)
  const [isLoadingUser, setIsLoadingUser] = useState<boolean>(
    () => localStorage.getItem(TOKEN_STORAGE_KEY) !== null,
  )

  // Xóa token khi hết hạn hoặc khi người dùng đăng xuất.
  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    setToken(null)
    setCurrentUser(null)
  }, [])

  // Mỗi khi có token mới thì lấy lại thông tin tài khoản.
  useEffect(() => {
    let isCancelled = false

    async function loadCurrentUser() {
      if (!token) {
        setCurrentUser(null)
        setIsLoadingUser(false)
        return
      }

      setIsLoadingUser(true)

      try {
        const user = await apiFetch<CurrentUser>('/auth/me', { token })

        if (!isCancelled) {
          setCurrentUser(user)
        }
      } catch {
        // Token hết hạn hoặc không hợp lệ thì xóa phiên đăng nhập.
        if (!isCancelled) {
          clearSession()
        }
      } finally {
        if (!isCancelled) {
          setIsLoadingUser(false)
        }
      }
    }

    void loadCurrentUser()

    return () => {
      isCancelled = true
    }
  }, [clearSession, token])

  const login = useCallback(async (email: string, password: string) => {
    const tokenData = await apiFetch<TokenResponse>('/auth/login', {
      method: 'POST',
      body: { email, password },
    })

    localStorage.setItem(TOKEN_STORAGE_KEY, tokenData.access_token)
    setToken(tokenData.access_token)
  }, [])

  const register = useCallback(
    async (
      email: string,
      password: string,
      role: 'candidate' | 'employer',
    ) => {
      await apiFetch('/auth/register', {
        method: 'POST',
        body: { email, password, role },
      })

      await login(email, password)
    },
    [login],
  )

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      currentUser,
      isLoadingUser,
      login,
      register,
      logout: clearSession,
    }),
    [clearSession, currentUser, isLoadingUser, login, register, token],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export default AuthProvider
