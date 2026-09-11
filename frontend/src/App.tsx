import PublicJobs from './PublicJobs'
import ProfileWorkspace from './ProfileWorkspace'
import EmployerJobs from './EmployerJobs'
import CandidateApplications from './CandidateApplications'
import { useEffect, useState, type FormEvent } from 'react'

type AuthMode = 'login' | 'register'
type RegistrationRole = 'candidate' | 'employer'

type CurrentUser = {
  id: number
  email: string
  role: string
  is_active: boolean
}

type TokenResponse = {
  access_token: string
  token_type: string
}

const API_URL = import.meta.env.VITE_API_URL

const roleLabels: Record<string, string> = {
  candidate: 'Ứng viên',
  employer: 'Nhà tuyển dụng',
  admin: 'Quản trị viên',
}

async function readErrorMessage(response: Response) {
  const data = (await response.json().catch(() => null)) as {
    detail?: string
  } | null

  return data?.detail ?? 'Đã xảy ra lỗi. Vui lòng thử lại.'
}

function App() {
  const [backendStatus, setBackendStatus] = useState('Đang kiểm tra...')
  const [authMode, setAuthMode] = useState<AuthMode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<RegistrationRole>('candidate')
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem('access_token'),
  )
  const [currentUser, setCurrentUser] = useState<CurrentUser | null>(null)
  const [message, setMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [jobsVersion, setJobsVersion] = useState(0)
  const [applicationsVersion, setApplicationsVersion] = useState(0)

  useEffect(() => {
    fetch(`${API_URL}/health`)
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

  useEffect(() => {
    if (!token) {
      return
    }

    let isCancelled = false

    fetch(`${API_URL}/auth/me`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(await readErrorMessage(response))
        }

        return response.json() as Promise<CurrentUser>
      })
      .then((user) => {
        if (!isCancelled) {
          setCurrentUser(user)
        }
      })
      .catch(() => {
        if (!isCancelled) {
          localStorage.removeItem('access_token')
          setCurrentUser(null)
          setToken(null)
          setMessage('Phiên đăng nhập không còn hợp lệ.')
        }
      })

    return () => {
      isCancelled = true
    }
  }, [token])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')
    setIsSubmitting(true)

    try {
      if (authMode === 'register') {
        const registerResponse = await fetch(`${API_URL}/auth/register`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            email,
            password,
            role,
          }),
        })

        if (!registerResponse.ok) {
          throw new Error(await readErrorMessage(registerResponse))
        }
      }

      const loginResponse = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          email,
          password,
        }),
      })

      if (!loginResponse.ok) {
        throw new Error(await readErrorMessage(loginResponse))
      }

      const tokenData = (await loginResponse.json()) as TokenResponse

      localStorage.setItem('access_token', tokenData.access_token)
      setToken(tokenData.access_token)
      setPassword('')
      setMessage(
        authMode === 'register'
          ? 'Đăng ký và đăng nhập thành công.'
          : 'Đăng nhập thành công.',
      )
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Đã xảy ra lỗi. Vui lòng thử lại.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleLogout() {
    localStorage.removeItem('access_token')
    setToken(null)
    setCurrentUser(null)
    setMessage('Đã đăng xuất.')
  }

  function changeAuthMode(mode: AuthMode) {
    setAuthMode(mode)
    setMessage('')
  }

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-10">
      <div className="mx-auto max-w-lg">
        <div className="mb-6 flex items-center justify-between">
          <h1 className="text-3xl font-bold text-blue-700">
            AI Job Portal
          </h1>
          <span className="rounded-full bg-white px-3 py-1 text-sm text-slate-600 shadow">
            Backend: {backendStatus}
          </span>
        </div>

        <section className="rounded-2xl bg-white p-6 shadow-lg">
          {currentUser ? (
            <div>
              <p className="text-sm font-medium text-emerald-600">
                Đang đăng nhập
              </p>
              <h2 className="mt-2 text-2xl font-semibold text-slate-900">
                {currentUser.email}
              </h2>

              <p className="mt-2 text-slate-600">
                Vai trò: {roleLabels[currentUser.role] ?? currentUser.role}
              </p>

              {token && (
                <ProfileWorkspace
                  token={token}
                  role={currentUser.role}
                />
              )}

              {token && currentUser.role === 'candidate' && (
                <CandidateApplications
                  token={token}
                  refreshKey={applicationsVersion}
                  onApplicationsChanged={() =>
                    setApplicationsVersion((version) => version + 1)
                  }
                />
              )}

              {token && currentUser.role === 'employer' && (
                <EmployerJobs
                  token={token}
                  onJobsChanged={() =>
                    setJobsVersion((version) => version + 1)
                  }
                />
              )}

              {message && (
                <p className="mt-4 rounded-lg bg-slate-100 p-3 text-sm text-slate-700">
                  {message}
                </p>
              )}

              <button
                type="button"
                onClick={handleLogout}
                className="mt-6 w-full rounded-lg border border-slate-300 px-4 py-2 font-medium text-slate-700 hover:bg-slate-50"
              >
                Đăng xuất
              </button>
            </div>
          ) : token ? (
            <p className="text-slate-600">Đang tải thông tin tài khoản...</p>
          ) : (
            <div>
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
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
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
                      authMode === 'login'
                        ? 'current-password'
                        : 'new-password'
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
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
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                    >
                      <option value="candidate">Ứng viên</option>
                      <option value="employer">Nhà tuyển dụng</option>
                    </select>
                  </div>
                )}

                {message && (
                  <p className="rounded-lg bg-slate-100 p-3 text-sm text-slate-700">
                    {message}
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
            </div>
          )}
        </section>

        <PublicJobs
          refreshKey={jobsVersion}
          token={token}
          role={currentUser?.role ?? null}
          onApplied={() =>
            setApplicationsVersion((version) => version + 1)
          }
        />
      </div>
    </main>
  )
}

export default App