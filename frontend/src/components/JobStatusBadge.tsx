// Nhãn cho biết tin tuyển dụng đang mở hay đã tạm dừng.
function JobStatusBadge({ isActive }: { isActive: boolean }) {
  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-semibold ${
        isActive
          ? 'bg-emerald-50 text-emerald-700'
          : 'bg-slate-100 text-slate-600'
      }`}
    >
      {isActive ? 'Đang tuyển' : 'Đã tạm dừng'}
    </span>
  )
}

export default JobStatusBadge
