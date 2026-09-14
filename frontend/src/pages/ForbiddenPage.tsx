import { Link } from 'react-router-dom'

import { roleLabels } from '../auth/AuthContext'
import { useAuth } from '../auth/useAuth'

// Trang hiển thị khi tài khoản không đúng vai trò được phép.
function ForbiddenPage() {
  const { currentUser } = useAuth()

  return (
    <section className="rounded-2xl bg-white p-8 text-center shadow-lg">
      <p className="text-5xl font-bold text-slate-300">403</p>
      <h1 className="mt-3 text-2xl font-bold text-slate-900">
        Bạn không có quyền truy cập
      </h1>
      <p className="mt-2 text-slate-600">
        Trang này không dành cho tài khoản{' '}
        {roleLabels[currentUser?.role ?? ''] ?? 'hiện tại'}.
      </p>
      <Link
        to="/jobs"
        className="mt-6 inline-block rounded-lg bg-blue-700 px-5 py-2.5 font-semibold text-white hover:bg-blue-800"
      >
        Xem việc làm đang tuyển
      </Link>
    </section>
  )
}

export default ForbiddenPage
