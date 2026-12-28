import {
  APPLICATION_STATUSES,
  getStatusDisplay,
  type ApplicationStatus,
} from '../lib/applicationStatus'
import type { EmployerApplication } from '../types'

type Props = {
  applications: EmployerApplication[]
  updatingApplicationId: number | null
  onChangeStatus: (applicationId: number, status: ApplicationStatus) => void
}

// Danh sách ứng viên của một tin, kèm các nút đổi trạng thái đơn.
function JobApplicantList({
  applications,
  updatingApplicationId,
  onChangeStatus,
}: Props) {
  return (
    <div className="mt-4 rounded-lg bg-slate-50 p-4">
      <h4 className="text-sm font-semibold text-slate-900">
        Ứng viên đã ứng tuyển
      </h4>

      {applications.length === 0 ? (
        <p className="mt-2 text-sm text-slate-600">
          Chưa có ứng viên nào ứng tuyển tin này.
        </p>
      ) : (
        <ul className="mt-3 space-y-2">
          {applications.map((application) => {
            const statusDisplay = getStatusDisplay(application.status)

            return (
              <li
                key={application.id}
                className="rounded-lg bg-white p-3 text-sm"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="font-medium text-slate-900">
                      {application.full_name}
                    </p>
                    <p className="text-slate-600">{application.email}</p>
                    <p className="text-slate-600">
                      {application.location ?? 'Chưa cập nhật địa điểm'}
                    </p>
                  </div>

                  <span
                    className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${statusDisplay.badgeClassName}`}
                  >
                    {statusDisplay.employerLabel}
                  </span>
                </div>

                <div className="mt-3 flex flex-wrap gap-2">
                  {APPLICATION_STATUSES.filter(
                    (option) => option !== application.status,
                  ).map((option) => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => onChangeStatus(application.id, option)}
                      disabled={updatingApplicationId === application.id}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {getStatusDisplay(option).employerLabel}
                    </button>
                  ))}
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

export default JobApplicantList
