import { useEffect, useState } from 'react'

type PublicJob = {
  id: number
  title: string
  description: string
  requirements: string
  location: string | null
  employment_type: string | null
  company_name: string
  created_at: string
}

type CandidateApplication = {
  job_id: number
}

const API_URL = import.meta.env.VITE_API_URL

type PublicJobsProps = {
  refreshKey: number
  token: string | null
  role: string | null
  onApplied: () => void
}

async function readErrorMessage(response: Response) {
  const data = (await response.json().catch(() => null)) as {
    detail?: string
  } | null

  return data?.detail ?? 'Đã xảy ra lỗi. Vui lòng thử lại.'
}

function PublicJobs({ refreshKey, token, role, onApplied }: PublicJobsProps) {
  const [jobs, setJobs] = useState<PublicJob[]>([])
  const [selectedJob, setSelectedJob] = useState<PublicJob | null>(null)
  const [appliedJobIds, setAppliedJobIds] = useState<number[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isLoadingDetail, setIsLoadingDetail] = useState(false)
  const [isApplying, setIsApplying] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [applicationMessage, setApplicationMessage] = useState('')

  useEffect(() => {
    let isCancelled = false

    fetch(`${API_URL}/jobs`)
      .then((response) => {
        if (!response.ok) {
          throw new Error('Không thể tải danh sách việc làm.')
        }

        return response.json() as Promise<PublicJob[]>
      })
      .then((data) => {
        if (!isCancelled) {
          setJobs(data)
        }
      })
      .catch((error) => {
        if (!isCancelled) {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải danh sách việc làm.',
          )
        }
      })
      .finally(() => {
        if (!isCancelled) {
          setIsLoading(false)
        }
      })

    return () => {
      isCancelled = true
    }
  }, [refreshKey])

    useEffect(() => {
      if (!token || role !== 'candidate') {
        return
      }

      let isCancelled = false

    fetch(`${API_URL}/candidate/applications`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })
      .then(async (response) => {
        if (response.status === 409) {
          return [] as CandidateApplication[]
        }

        if (!response.ok) {
          throw new Error(await readErrorMessage(response))
        }

        return response.json() as Promise<CandidateApplication[]>
      })
      .then((applications) => {
        if (!isCancelled) {
          setAppliedJobIds(
            applications.map((application) => application.job_id),
          )
        }
      })
      .catch(() => {
        if (!isCancelled) {
          setAppliedJobIds([])
        }
      })

    return () => {
      isCancelled = true
    }
  }, [refreshKey, role, token])

  async function openJobDetail(jobId: number) {
    setIsLoadingDetail(true)
    setErrorMessage('')
    setApplicationMessage('')

    try {
      const response = await fetch(`${API_URL}/jobs/${jobId}`)

      if (!response.ok) {
        throw new Error('Không thể tải chi tiết việc làm.')
      }

      const job = (await response.json()) as PublicJob
      setSelectedJob(job)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể tải chi tiết việc làm.',
      )
    } finally {
      setIsLoadingDetail(false)
    }
  }

  async function applyToJob(jobId: number) {
    if (!token) {
      setApplicationMessage('Bạn cần đăng nhập bằng tài khoản ứng viên.')
      return
    }

    setIsApplying(true)
    setApplicationMessage('')

    try {
      const response = await fetch(
        `${API_URL}/candidate/applications/${jobId}`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        },
      )

      if (!response.ok) {
        throw new Error(await readErrorMessage(response))
      }

      setAppliedJobIds((current) => [...current, jobId])
      setApplicationMessage('Ứng tuyển thành công.')
      onApplied()
    } catch (error) {
      setApplicationMessage(
        error instanceof Error ? error.message : 'Không thể ứng tuyển.',
      )
    } finally {
      setIsApplying(false)
    }
  }

  return (
    <section className="mt-8 rounded-2xl bg-white p-6 shadow-lg">
      <div className="mb-5">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-700">
          Cơ hội nghề nghiệp
        </p>
        <h2 className="mt-1 text-2xl font-bold text-slate-900">
          Việc làm đang tuyển
        </h2>
      </div>

      {isLoading ? (
        <p className="text-slate-600">Đang tải việc làm...</p>
      ) : errorMessage ? (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {errorMessage}
        </p>
      ) : jobs.length === 0 ? (
        <p className="text-slate-600">
          Hiện chưa có công việc đang tuyển.
        </p>
      ) : (
        <div className="space-y-3">
          {jobs.map((job) => (
            <article
              key={job.id}
              className="rounded-xl border border-slate-200 p-4"
            >
              <h3 className="text-lg font-semibold text-slate-900">
                {job.title}
              </h3>
              <p className="mt-1 text-sm font-medium text-blue-700">
                {job.company_name}
              </p>
              <p className="mt-2 text-sm text-slate-600">
                {job.location ?? 'Không yêu cầu địa điểm'}
                {' · '}
                {job.employment_type ?? 'Chưa xác định loại hình'}
              </p>
              <button
                type="button"
                onClick={() => openJobDetail(job.id)}
                disabled={isLoadingDetail}
                className="mt-3 rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
              >
                Xem chi tiết
              </button>
            </article>
          ))}
        </div>
      )}

      {selectedJob && (
        <div className="mt-6 rounded-xl border border-blue-200 bg-blue-50 p-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="text-xl font-bold text-slate-900">
                {selectedJob.title}
              </h3>
              <p className="mt-1 font-medium text-blue-700">
                {selectedJob.company_name}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setSelectedJob(null)}
              className="text-sm font-medium text-slate-600 hover:text-slate-900"
            >
              Đóng
            </button>
          </div>

          <div className="mt-5 space-y-4 text-sm text-slate-700">
            <div>
              <h4 className="font-semibold text-slate-900">Mô tả</h4>
              <p className="mt-1 whitespace-pre-line">
                {selectedJob.description}
              </p>
            </div>
            <div>
              <h4 className="font-semibold text-slate-900">Yêu cầu</h4>
              <p className="mt-1 whitespace-pre-line">
                {selectedJob.requirements}
              </p>
            </div>
            <p>Địa điểm: {selectedJob.location ?? 'Không yêu cầu'}</p>
            <p>
              Loại hình:{' '}
              {selectedJob.employment_type ?? 'Chưa xác định'}
            </p>
          </div>

          {role === 'candidate' && (
            <div className="mt-5">
              <button
                type="button"
                onClick={() => applyToJob(selectedJob.id)}
                disabled={
                  isApplying || appliedJobIds.includes(selectedJob.id)
                }
                className="w-full rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400"
              >
                {appliedJobIds.includes(selectedJob.id)
                  ? 'Đã ứng tuyển'
                  : isApplying
                    ? 'Đang ứng tuyển...'
                    : 'Ứng tuyển'}
              </button>

              {applicationMessage && (
                <p className="mt-3 rounded-lg bg-white p-3 text-sm text-slate-700">
                  {applicationMessage}
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  )
}

export default PublicJobs
