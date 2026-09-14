import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import { ApiError } from '../lib/api'

type AuthMode = 'login' | 'register'
type RegistrationRole = 'candidate' | 'employer'

const inputClassName =
  'w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100'

// Trang đăng nhập và đăng ký tài khoản ứng viên hoặc nhà tuyển dụng.
function LoginPage() {
  const { currentUser, isLoadingUser, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [authMode, setAuthMode] = useState<AuthMode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<RegistrationRole>('candidate')
  const [errorMessage, setErrorMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  // Trang người dùng muốn vào trước khi bị chuyển tới đây.
  const redirectTo =
    (location.state as { from?: string } | null)?.from ?? '/jobs'

  if (isLoadingUser) {
    return (
      <p className="rounded-2xl bg-white p-6 text-slate-600 shadow">
        Đang kiểm tra phiên đăng nhập...
      </p>
    )
  }

  if (currentUser) {
    return <Navigate to="/jobs" replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage('')
    setIsSubmitting(true)

    try {
      if (authMode === 'register') {
        await register(email, password, role)
      } else {
        await login(email, password)
      }

      navigate(redirectTo, { replace: true })
    } catch (error) {
      setErrorMessage(
        error instanceof ApiError || error instanceof Error
          ? error.message
          : 'Đã xảy ra lỗi. Vui lòng thử lại.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  function changeAuthMode(mode: AuthMode) {
    setAuthMode(mode)
    setErrorMessage('')
  }

  return (
    <div className="mx-auto max-w-md">
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <div className="mb-6 grid grid-cols-2 rounded-lg bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => changeAuthMode('login')}
            className={`rounded-md px-4 py-2 font-medium ${
              authMode === 'login'
                ? 'bg-white text-blue-700 shadow'
                : 'text-slate-600'
            }`}
          >
            Đăng nhập
          </button>
          <button
            type="button"
            onClick={() => changeAuthMode('register')}
            className={`rounded-md px-4 py-2 font-medium ${
              authMode === 'register'
                ? 'bg-white text-blue-700 shadow'
                : 'text-slate-600'
            }`}
          >
            Đăng ký
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="email"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Email
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              autoComplete="email"
              className={inputClassName}
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Mật khẩu
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              minLength={8}
              autoComplete={
                authMode === 'login' ? 'current-password' : 'new-password'
              }
              className={inputClassName}
            />
            <p className="mt-1 text-xs text-slate-500">
              Mật khẩu cần ít nhất 8 ký tự.
            </p>
          </div>

          {authMode === 'register' && (
            <div>
              <label
                htmlFor="role"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Loại tài khoản
              </label>
              <select
                id="role"
                value={role}
                onChange={(event) =>
                  setRole(event.target.value as RegistrationRole)
                }
                className={inputClassName}
              >
                <option value="candidate">Ứng viên</option>
                <option value="employer">Nhà tuyển dụng</option>
              </select>
            </div>
          )}

          {errorMessage && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {errorMessage}
            </p>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting
              ? 'Đang xử lý...'
              : authMode === 'login'
                ? 'Đăng nhập'
                : 'Đăng ký'}
          </button>
        </form>
      </section>
    </div>
  )
}

export default LoginPage
