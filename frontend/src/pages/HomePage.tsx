import { Link } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import BackendStatus from '../components/BackendStatus'

// Trang chủ giới thiệu hệ thống và dẫn người dùng tới việc cần làm tiếp theo.
function HomePage() {
  const { currentUser } = useAuth()

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-white p-8 shadow-lg">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-700">
          Hệ thống tuyển dụng
        </p>
        <h1 className="mt-2 text-3xl font-bold text-slate-900">
          Đánh giá CV và đề xuất việc làm phù hợp
        </h1>
        <p className="mt-3 max-w-2xl text-slate-600">
          Ứng viên tạo hồ sơ và ứng tuyển trực tuyến. Nhà tuyển dụng đăng tin
          và quản lý danh sách ứng viên ở cùng một nơi.
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/jobs"
            className="rounded-lg bg-blue-700 px-5 py-2.5 font-semibold text-white hover:bg-blue-800"
          >
            Xem việc làm đang tuyển
          </Link>

          {!currentUser && (
            <Link
              to="/login"
              className="rounded-lg border border-slate-300 px-5 py-2.5 font-semibold text-slate-700 hover:bg-slate-50"
            >
              Đăng nhập / Đăng ký
            </Link>
          )}

          {currentUser?.role === 'candidate' && (
            <Link
              to="/profile"
              className="rounded-lg border border-slate-300 px-5 py-2.5 font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cập nhật hồ sơ ứng viên
            </Link>
          )}

          {currentUser?.role === 'employer' && (
            <Link
              to="/employer/jobs"
              className="rounded-lg border border-slate-300 px-5 py-2.5 font-semibold text-slate-700 hover:bg-slate-50"
            >
              Quản lý tin tuyển dụng
            </Link>
          )}
        </div>
      </section>

      <BackendStatus />
    </div>
  )
}

export default HomePage
