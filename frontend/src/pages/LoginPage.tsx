import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import FieldError from '../components/FieldError'
import { ApiError } from '../lib/api'
import {
  MINIMUM_PASSWORD_LENGTH,
  collectErrors,
  fieldClassName,
  validateEmail,
  validatePassword,
  validatePasswordConfirmation,
  type FieldErrors,
} from '../lib/validation'

type AuthMode = 'login' | 'register'
type RegistrationRole = 'candidate' | 'employer'

// Trang đăng nhập và đăng ký tài khoản ứng viên hoặc nhà tuyển dụng.
function LoginPage() {
  const { currentUser, isLoadingUser, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [authMode, setAuthMode] = useState<AuthMode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordConfirmation, setPasswordConfirmation] = useState('')
  const [role, setRole] = useState<RegistrationRole>('candidate')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState('')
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
    setFormError('')

    const errors = collectErrors({
      email: validateEmail(email),
      password: validatePassword(password),
      // Xác nhận mật khẩu chỉ bắt buộc khi đăng ký.
      passwordConfirmation:
        authMode === 'register'
          ? validatePasswordConfirmation(password, passwordConfirmation)
          : null,
    })

    setFieldErrors(errors)

    if (Object.keys(errors).length > 0) {
      return
    }

    setIsSubmitting(true)

    try {
      if (authMode === 'register') {
        await register(email.trim(), password, role)
      } else {
        await login(email.trim(), password)
      }

      navigate(redirectTo, { replace: true })
    } catch (error) {
      setFormError(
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
    setFormError('')
    setFieldErrors({})
    setPasswordConfirmation('')
  }

  return (
    <div className="mx-auto max-w-md">
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <div className="mb-6 grid grid-cols-2 rounded-lg bg-slate-100 p-1">
          {(['login', 'register'] as AuthMode[]).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => changeAuthMode(mode)}
              className={`rounded-md px-4 py-2 font-medium ${
                authMode === mode
                  ? 'bg-white text-blue-700 shadow'
                  : 'text-slate-600'
              }`}
            >
              {mode === 'login' ? 'Đăng nhập' : 'Đăng ký'}
            </button>
          ))}
        </div>

        {/* noValidate để dùng thông báo lỗi tiếng Việt của mình thay vì
            thông báo mặc định của trình duyệt. */}
        <form onSubmit={handleSubmit} noValidate className="space-y-4">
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
              autoComplete="email"
              aria-invalid={Boolean(fieldErrors.email)}
              className={fieldClassName(Boolean(fieldErrors.email))}
            />
            <FieldError message={fieldErrors.email} />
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
              autoComplete={
                authMode === 'login' ? 'current-password' : 'new-password'
              }
              aria-invalid={Boolean(fieldErrors.password)}
              className={fieldClassName(Boolean(fieldErrors.password))}
            />
            {fieldErrors.password ? (
              <FieldError message={fieldErrors.password} />
            ) : (
              <p className="mt-1 text-xs text-slate-500">
                Mật khẩu cần ít nhất {MINIMUM_PASSWORD_LENGTH} ký tự.
              </p>
            )}
          </div>

          {authMode === 'register' && (
            <>
              <div>
                <label
                  htmlFor="password-confirmation"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  Nhập lại mật khẩu
                </label>
                <input
                  id="password-confirmation"
                  type="password"
                  value={passwordConfirmation}
                  onChange={(event) =>
                    setPasswordConfirmation(event.target.value)
                  }
                  autoComplete="new-password"
                  aria-invalid={Boolean(fieldErrors.passwordConfirmation)}
                  className={fieldClassName(
                    Boolean(fieldErrors.passwordConfirmation),
                  )}
                />
                <FieldError message={fieldErrors.passwordConfirmation} />
              </div>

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
                  className={fieldClassName(false)}
                >
                  <option value="candidate">Ứng viên</option>
                  <option value="employer">Nhà tuyển dụng</option>
                </select>
              </div>
            </>
          )}

          {formError && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {formError}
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
