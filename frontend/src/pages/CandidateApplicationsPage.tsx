import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import { ApiError, apiFetch } from '../lib/api'
import { getStatusDisplay } from '../lib/applicationStatus'
import type { CandidateApplication } from '../types'

// Danh sách việc làm ứng viên đã ứng tuyển, kèm thao tác hủy ứng tuyển.
function CandidateApplicationsPage() {
  const { token } = useAuth()

  const [applications, setApplications] = useState<CandidateApplication[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')
  const [needsProfile, setNeedsProfile] = useState(false)
  const [cancellingJobId, setCancellingJobId] = useState<number | null>(null)

  useEffect(() => {
    let isCancelled = false

    async function loadApplications() {
      if (!token) {
        return
      }

      setIsLoading(true)
      setErrorMessage('')
      setNeedsProfile(false)

      try {
        const data = await apiFetch<CandidateApplication[]>(
          '/candidate/applications',
          { token },
        )

        if (!isCancelled) {
          setApplications(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        // 409 nghĩa là ứng viên chưa tạo hồ sơ.
        if (error instanceof ApiError && error.status === 409) {
          setApplications([])
          setNeedsProfile(true)
        } else {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải danh sách ứng tuyển.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadApplications()

    return () => {
      isCancelled = true
    }
  }, [token])

  async function cancelApplication(jobId: number) {
    const confirmed = window.confirm(
      'Bạn có chắc muốn hủy ứng tuyển công việc này?',
    )

    if (!confirmed || !token) {
      return
    }

    setCancellingJobId(jobId)
    setErrorMessage('')

    try {
      await apiFetch(`/candidate/applications/${jobId}`, {
        method: 'DELETE',
        token,
      })

      setApplications((current) =>
        current.filter((application) => application.job_id !== jobId),
      )
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Không thể hủy ứng tuyển.',
      )
    } finally {
      setCancellingJobId(null)
    }
  }

  return (
    <section className="rounded-2xl bg-white p-6 shadow-lg">
      <h1 className="text-2xl font-bold text-slate-900">
        Việc làm đã ứng tuyển
      </h1>

      {isLoading ? (
        <p className="mt-4 text-slate-600">Đang tải...</p>
      ) : errorMessage ? (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {errorMessage}
        </p>
      ) : needsProfile ? (
        <div className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-800">
          <p>Bạn cần tạo hồ sơ ứng viên trước khi ứng tuyển.</p>
          <Link
            to="/profile"
            className="mt-2 inline-block font-semibold text-amber-900 hover:underline"
          >
            Tạo hồ sơ ngay
          </Link>
        </div>
      ) : applications.length === 0 ? (
        <div className="mt-4 text-slate-600">
          <p>Bạn chưa ứng tuyển công việc nào.</p>
          <Link
            to="/jobs"
            className="mt-3 inline-block rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800"
          >
            Tìm việc làm phù hợp
          </Link>
        </div>
      ) : (
        <div className="mt-5 space-y-3">
          {applications.map((application) => (
            <article
              key={application.id}
              className="rounded-xl border border-slate-200 p-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  {/* Tin không còn mở thì không có trang chi tiết công khai,
                      nên bỏ liên kết để tránh dẫn vào trang 404. */}
                  {application.job_availability === 'available' ? (
                    <Link
                      to={`/jobs/${application.job_id}`}
                      className="font-semibold text-slate-900 hover:text-blue-700"
                    >
                      {application.title}
                    </Link>
                  ) : (
                    <p className="font-semibold text-slate-500">
                      {application.title}
                    </p>
                  )}

                  <p
                    className={`mt-1 text-sm font-medium ${
                      application.job_availability === 'available'
                        ? 'text-blue-700'
                        : 'text-slate-500'
                    }`}
                  >
                    {application.company_name}
                  </p>
                </div>

                <div className="flex shrink-0 flex-wrap justify-end gap-2">
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      getStatusDisplay(application.status).badgeClassName
                    }`}
                  >
                    {getStatusDisplay(application.status).candidateLabel}
                  </span>

                  {application.job_availability !== 'available' && (
                    <span className="rounded-full bg-slate-200 px-3 py-1 text-xs font-semibold text-slate-700">
                      {application.job_availability === 'paused'
                        ? 'Tin đã tạm dừng'
                        : 'Không khả dụng'}
                    </span>
                  )}
                </div>
              </div>

              <p className="mt-2 text-sm text-slate-600">
                {application.location ?? 'Không yêu cầu địa điểm'}
                {' · '}
                {application.employment_type ?? 'Chưa xác định loại hình'}
              </p>

              {application.job_availability === 'paused' && (
                <p className="mt-2 text-sm text-slate-600">
                  Nhà tuyển dụng đã tạm dừng tin này. Đơn của bạn vẫn được giữ
                  lại và sẽ hiển thị bình thường nếu tin được mở lại.
                </p>
              )}

              {application.job_availability === 'unavailable' && (
                <p className="mt-2 text-sm text-slate-600">
                  Tin này hiện không khả dụng do tài khoản nhà tuyển dụng đang
                  bị khóa. Đơn của bạn vẫn được giữ lại.
                </p>
              )}

              <button
                type="button"
                onClick={() => cancelApplication(application.job_id)}
                disabled={cancellingJobId === application.job_id}
                className="mt-3 rounded-lg border border-red-300 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {cancellingJobId === application.job_id
                  ? 'Đang hủy...'
                  : 'Hủy ứng tuyển'}
              </button>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export default CandidateApplicationsPage
