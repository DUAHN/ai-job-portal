import { NavLink, Outlet, useNavigate } from 'react-router-dom'

import { roleLabels } from '../auth/AuthContext'
import { useAuth } from '../auth/useAuth'

type NavItem = {
  to: string
  label: string
}

// Các mục điều hướng hiển thị theo vai trò tài khoản.
function buildNavItems(role: string | null): NavItem[] {
  const items: NavItem[] = [
    { to: '/', label: 'Trang chủ' },
    { to: '/jobs', label: 'Việc làm' },
  ]

  if (role === 'candidate') {
    items.push({ to: '/candidate/applications', label: 'Đã ứng tuyển' })
    items.push({ to: '/candidate/cv', label: 'CV của tôi' })
    items.push({ to: '/profile', label: 'Hồ sơ' })
  }

  if (role === 'employer') {
    items.push({ to: '/employer/jobs', label: 'Quản lý tin tuyển dụng' })
    items.push({ to: '/profile', label: 'Hồ sơ doanh nghiệp' })
  }

  if (role === 'admin') {
    items.push({ to: '/admin', label: 'Quản trị' })
  }

  return items
}

function navLinkClassName({ isActive }: { isActive: boolean }) {
  return [
    'rounded-lg px-3 py-2 text-sm font-medium transition',
    isActive
      ? 'bg-blue-50 text-blue-700'
      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
  ].join(' ')
}

// Khung chung cho mọi trang: thanh điều hướng, nội dung và chân trang.
function Layout() {
  const { currentUser, logout } = useAuth()
  const navigate = useNavigate()

  const navItems = buildNavItems(currentUser?.role ?? null)

  function handleLogout() {
    logout()
    navigate('/')
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-100">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-4 px-4 py-4">
          <NavLink to="/" className="text-xl font-bold text-blue-700">
            AI Job Portal
          </NavLink>

          <nav className="flex flex-wrap items-center gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={navLinkClassName}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-3">
            {currentUser ? (
              <>
                <div className="text-right">
                  <p className="text-sm font-medium text-slate-900">
                    {currentUser.email}
                  </p>
                  <p className="text-xs text-slate-500">
                    {roleLabels[currentUser.role] ?? currentUser.role}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  Đăng xuất
                </button>
              </>
            ) : (
              <NavLink
                to="/login"
                className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800"
              >
                Đăng nhập
              </NavLink>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-5xl px-4 py-5 text-sm text-slate-500">
          Hệ thống đánh giá CV và đề xuất việc làm phù hợp
        </div>
      </footer>
    </div>
  )
}

export default Layout
