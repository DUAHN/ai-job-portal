import { Link } from 'react-router-dom'

// Trang hiển thị khi đường dẫn không tồn tại.
function NotFoundPage() {
  return (
    <section className="rounded-2xl bg-white p-8 text-center shadow-lg">
      <p className="text-5xl font-bold text-slate-300">404</p>
      <h1 className="mt-3 text-2xl font-bold text-slate-900">
        Không tìm thấy trang
      </h1>
      <p className="mt-2 text-slate-600">
        Đường dẫn bạn truy cập không tồn tại hoặc đã được thay đổi.
      </p>
      <Link
        to="/"
        className="mt-6 inline-block rounded-lg bg-blue-700 px-5 py-2.5 font-semibold text-white hover:bg-blue-800"
      >
        Về trang chủ
      </Link>
    </section>
  )
}

export default NotFoundPage
