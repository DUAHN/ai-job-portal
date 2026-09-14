import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'

type ProtectedRouteProps = {
  // Nếu bỏ trống thì chỉ cần đăng nhập, không giới hạn vai trò.
  allowedRoles?: string[]
}

// Chặn các trang cần đăng nhập hoặc cần đúng vai trò.
function ProtectedRoute({ allowedRoles }: ProtectedRouteProps) {
  const { currentUser, isLoadingUser, token } = useAuth()
  const location = useLocation()

  // Chờ kiểm tra xong token đã lưu, tránh đá người dùng ra ngoài khi F5.
  if (isLoadingUser) {
    return (
      <p className="rounded-2xl bg-white p-6 text-slate-600 shadow">
        Đang kiểm tra phiên đăng nhập...
      </p>
    )
  }

  if (!token || !currentUser) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />
  }

  if (allowedRoles && !allowedRoles.includes(currentUser.role)) {
    return <Navigate to="/forbidden" replace />
  }

  return <Outlet />
}

export default ProtectedRoute
