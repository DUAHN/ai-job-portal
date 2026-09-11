import { useEffect, useState } from 'react'

type CandidateApplication = {
  id: number
  job_id: number
  title: string
  company_name: string
  location: string | null
  employment_type: string | null
  status: string
  applied_at: string
}

type CandidateApplicationsProps = {
  token: string
  refreshKey: number
  onApplicationsChanged: () => void
}

const API_URL = import.meta.env.VITE_API_URL

function CandidateApplications({
  token,
  refreshKey,
  onApplicationsChanged,
}: CandidateApplicationsProps) {
  const [applications, setApplications] = useState<CandidateApplication[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [message, setMessage] = useState('')
  const [cancellingId, setCancellingId] = useState<number | null>(null)

  useEffect(() => {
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
          throw new Error('Không thể tải danh sách ứng tuyển.')
        }

        return response.json() as Promise<CandidateApplication[]>
      })
      .then((data) => {
        if (!isCancelled) {
          setApplications(data)
        }
      })
      .catch((error) => {
        if (!isCancelled) {
          setMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải danh sách ứng tuyển.',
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
  }, [refreshKey, token])

  async function cancelApplication(jobId: number) {
    const confirmed = window.confirm(
      'Bạn có chắc muốn hủy ứng tuyển công việc này?',
    )

    if (!confirmed) {
      return
    }

    setCancellingId(jobId)
    setMessage('')

    try {
      const response = await fetch(
        `${API_URL}/candidate/applications/${jobId}`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        },
      )

      if (!response.ok) {
        const data = (await response.json().catch(() => null)) as {
          detail?: string
        } | null

        throw new Error(data?.detail ?? 'Không thể hủy ứng tuyển.')
      }

      setApplications((current) =>
        current.filter((application) => application.job_id !== jobId),
      )

      onApplicationsChanged()
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Không thể hủy ứng tuyển.',
      )
    } finally {
      setCancellingId(null)
    }
  }

  return (
    <div className="mt-6 border-t border-slate-200 pt-6">
      <h3 className="text-lg font-semibold text-slate-900">
        Việc làm đã ứng tuyển
      </h3>

      {isLoading ? (
        <p className="mt-3 text-sm text-slate-600">Đang tải...</p>
      ) : message ? (
        <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {message}
        </p>
      ) : applications.length === 0 ? (
        <p className="mt-3 text-sm text-slate-600">
          Bạn chưa ứng tuyển công việc nào.
        </p>
      ) : (
        <div className="mt-3 space-y-3">
          {applications.map((application) => (
            <article
              key={application.id}
              className="rounded-xl border border-slate-200 p-4"
            >
              <h4 className="font-semibold text-slate-900">
                {application.title}
              </h4>

              <p className="mt-1 text-sm font-medium text-blue-700">
                {application.company_name}
              </p>

              <p className="mt-2 text-sm text-slate-600">
                {application.location ?? 'Không yêu cầu địa điểm'}
                {' · '}
                {application.employment_type ?? 'Chưa xác định loại hình'}
              </p>

              <p className="mt-2 text-sm font-medium text-emerald-600">
                Đã ứng tuyển
              </p>

              <button
                type="button"
                onClick={() => cancelApplication(application.job_id)}
                disabled={cancellingId === application.job_id}
                className="mt-3 rounded-lg border border-red-300 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {cancellingId === application.job_id
                  ? 'Đang hủy...'
                  : 'Hủy ứng tuyển'}
              </button>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}

export default CandidateApplications