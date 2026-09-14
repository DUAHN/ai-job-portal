import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import { apiFetch } from '../lib/api'
import type { CandidateApplication, PublicJob } from '../types'

// Danh sách việc làm đang tuyển, có đánh dấu việc ứng viên đã ứng tuyển.
function JobsPage() {
  const { currentUser, token } = useAuth()

  const [jobs, setJobs] = useState<PublicJob[]>([])
  const [appliedJobIds, setAppliedJobIds] = useState<number[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')

  useEffect(() => {
    let isCancelled = false

    async function loadJobs() {
      setIsLoading(true)
      setErrorMessage('')

      try {
        const data = await apiFetch<PublicJob[]>('/jobs')

        if (!isCancelled) {
          setJobs(data)
        }
      } catch (error) {
        if (!isCancelled) {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải danh sách việc làm.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadJobs()

    return () => {
      isCancelled = true
    }
  }, [])

  useEffect(() => {
    let isCancelled = false

    async function loadAppliedJobIds() {
      if (!token || currentUser?.role !== 'candidate') {
        setAppliedJobIds([])
        return
      }

      try {
        const applications = await apiFetch<CandidateApplication[]>(
          '/candidate/applications',
          { token },
        )

        if (!isCancelled) {
          setAppliedJobIds(
            applications.map((application) => application.job_id),
          )
        }
      } catch {
        // Ứng viên chưa tạo hồ sơ sẽ nhận lỗi 409, coi như chưa ứng tuyển gì.
        if (!isCancelled) {
          setAppliedJobIds([])
        }
      }
    }

    void loadAppliedJobIds()

    return () => {
      isCancelled = true
    }
  }, [currentUser?.role, token])

  return (
    <section className="rounded-2xl bg-white p-6 shadow-lg">
      <div className="mb-5">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-700">
          Cơ hội nghề nghiệp
        </p>
        <h1 className="mt-1 text-2xl font-bold text-slate-900">
          Việc làm đang tuyển
        </h1>
      </div>

      {isLoading ? (
        <p className="text-slate-600">Đang tải việc làm...</p>
      ) : errorMessage ? (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {errorMessage}
        </p>
      ) : jobs.length === 0 ? (
        <p className="text-slate-600">Hiện chưa có công việc đang tuyển.</p>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {jobs.map((job) => (
            <article
              key={job.id}
              className="flex flex-col rounded-xl border border-slate-200 p-4"
            >
              <div className="flex items-start justify-between gap-3">
                <h2 className="text-lg font-semibold text-slate-900">
                  {job.title}
                </h2>

                {appliedJobIds.includes(job.id) && (
                  <span className="shrink-0 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                    Đã ứng tuyển
                  </span>
                )}
              </div>

              <p className="mt-1 text-sm font-medium text-blue-700">
                {job.company_name}
              </p>
              <p className="mt-2 text-sm text-slate-600">
                {job.location ?? 'Không yêu cầu địa điểm'}
                {' · '}
                {job.employment_type ?? 'Chưa xác định loại hình'}
              </p>

              <Link
                to={`/jobs/${job.id}`}
                className="mt-4 inline-block self-start rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700"
              >
                Xem chi tiết
              </Link>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export default JobsPage
