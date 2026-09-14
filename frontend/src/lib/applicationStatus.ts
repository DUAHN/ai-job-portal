// Các trạng thái đơn ứng tuyển, khớp với ApplicationStatus ở backend.
export const APPLICATION_STATUSES = [
  'submitted',
  'reviewing',
  'accepted',
  'rejected',
] as const

export type ApplicationStatus = (typeof APPLICATION_STATUSES)[number]

type StatusDisplay = {
  // Nhãn nhà tuyển dụng nhìn thấy khi quản lý đơn.
  employerLabel: string
  // Nhãn ứng viên nhìn thấy, viết theo góc nhìn của ứng viên.
  candidateLabel: string
  badgeClassName: string
}

const statusDisplays: Record<ApplicationStatus, StatusDisplay> = {
  submitted: {
    employerLabel: 'Mới nộp',
    candidateLabel: 'Chờ xem xét',
    badgeClassName: 'bg-slate-100 text-slate-700',
  },
  reviewing: {
    employerLabel: 'Đang xem xét',
    candidateLabel: 'Đang được xem xét',
    badgeClassName: 'bg-amber-50 text-amber-800',
  },
  accepted: {
    employerLabel: 'Đã chấp nhận',
    candidateLabel: 'Đã được chấp nhận',
    badgeClassName: 'bg-emerald-50 text-emerald-700',
  },
  rejected: {
    employerLabel: 'Đã từ chối',
    candidateLabel: 'Đã bị từ chối',
    badgeClassName: 'bg-red-50 text-red-700',
  },
}

// Trạng thái lạ vẫn phải hiển thị được thay vì làm vỡ giao diện.
const fallbackDisplay: StatusDisplay = {
  employerLabel: 'Không xác định',
  candidateLabel: 'Không xác định',
  badgeClassName: 'bg-slate-100 text-slate-700',
}

export function getStatusDisplay(status: string): StatusDisplay {
  return (
    statusDisplays[status as ApplicationStatus] ?? fallbackDisplay
  )
}
