import { useEffect, useState, type FormEvent } from 'react'

type EmployerJobsProps = {
  token: string
  onJobsChanged: () => void
}

type EmployerApplication = {
  id: number
  candidate_profile_id: number
  full_name: string
  email: string
  location: string | null
  status: string
  applied_at: string
}

type EmployerJob = {
  id: number
  title: string
  description: string
  requirements: string
  location: string | null
  employment_type: string | null
  is_active: boolean
  created_at: string
}

const API_URL = import.meta.env.VITE_API_URL

async function readErrorMessage(response: Response) {
  const data = (await response.json().catch(() => null)) as {
    detail?: string
  } | null

  return data?.detail ?? 'Đã xảy ra lỗi. Vui lòng thử lại.'
}

async function fetchEmployerJobs(token: string) {
  const response = await fetch(`${API_URL}/employer/jobs`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!response.ok) {
    throw new Error(await readErrorMessage(response))
  }

  return response.json() as Promise<EmployerJob[]>
}

function EmployerJobs({
  token,
  onJobsChanged,
}: EmployerJobsProps) {
  const [jobs, setJobs] = useState<EmployerJob[]>([])
  const [editingJobId, setEditingJobId] = useState<number | null>(null)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [requirements, setRequirements] = useState('')
  const [location, setLocation] = useState('')
  const [employmentType, setEmploymentType] = useState('')
  const [isActive, setIsActive] = useState(true)
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [applicationsJobId, setApplicationsJobId] = useState<number | null>(null)
  const [applications, setApplications] = useState<EmployerApplication[]>([])
  const [isLoadingApplications, setIsLoadingApplications] = useState(false)

  useEffect(() => {
    let isCancelled = false

    fetchEmployerJobs(token)
      .then((data) => {
        if (!isCancelled) {
          setJobs(data)
        }
      })
      .catch((error) => {
        if (!isCancelled) {
          setMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải việc làm.',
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
  }, [token])

  function resetForm() {
    setEditingJobId(null)
    setTitle('')
    setDescription('')
    setRequirements('')
    setLocation('')
    setEmploymentType('')
    setIsActive(true)
  }

  function startEditing(job: EmployerJob) {
    setEditingJobId(job.id)
    setTitle(job.title)
    setDescription(job.description)
    setRequirements(job.requirements)
    setLocation(job.location ?? '')
    setEmploymentType(job.employment_type ?? '')
    setIsActive(job.is_active)
    setMessage('')
  }

  async function reloadJobs() {
    const updatedJobs = await fetchEmployerJobs(token)
    setJobs(updatedJobs)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsSaving(true)
    setMessage('')

    const jobData = {
      title,
      description,
      requirements,
      location: location || null,
      employment_type: employmentType || null,
    }

    const endpoint = editingJobId
      ? `${API_URL}/employer/jobs/${editingJobId}`
      : `${API_URL}/employer/jobs`

    try {
      const response = await fetch(endpoint, {
        method: editingJobId ? 'PUT' : 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(
          editingJobId
            ? {
                ...jobData,
                is_active: isActive,
              }
            : jobData,
        ),
      })

      if (!response.ok) {
        throw new Error(await readErrorMessage(response))
      }

      const successMessage = editingJobId
        ? 'Đã cập nhật việc làm.'
        : 'Đã tạo việc làm mới.'

      resetForm()
      await reloadJobs()
      onJobsChanged()
      setMessage(successMessage)
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Không thể lưu việc làm.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function loadApplications(jobId: number) {
    if (applicationsJobId === jobId) {
      setApplicationsJobId(null)
      setApplications([])
      return
    }

    setIsLoadingApplications(true)
    setMessage('')

    try {
      const response = await fetch(
        `${API_URL}/employer/jobs/${jobId}/applications`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        },
      )

      if (!response.ok) {
        throw new Error(await readErrorMessage(response))
      }

      const data = (await response.json()) as EmployerApplication[]
      setApplicationsJobId(jobId)
      setApplications(data)
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Không thể tải danh sách ứng viên.',
      )
    } finally {
      setIsLoadingApplications(false)
    }
  }

  async function toggleJobStatus(job: EmployerJob) {
    setMessage('')

    try {
      const response = await fetch(
        `${API_URL}/employer/jobs/${job.id}`,
        {
          method: 'PUT',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            title: job.title,
            description: job.description,
            requirements: job.requirements,
            location: job.location,
            employment_type: job.employment_type,
            is_active: !job.is_active,
          }),
        },
      )

      if (!response.ok) {
        throw new Error(await readErrorMessage(response))
      }

      await reloadJobs()
      onJobsChanged()
      setMessage(
        job.is_active
          ? 'Đã tạm dừng việc làm.'
          : 'Đã mở lại việc làm.',
      )
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Không thể thay đổi trạng thái việc làm.',
      )
    }
  }

  return (
    <div className="mt-6 border-t border-slate-200 pt-6">
      <h3 className="text-lg font-semibold text-slate-900">
        Quản lý việc làm
      </h3>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div>
          <label
            htmlFor="job-title"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Tiêu đề
          </label>
          <input
            id="job-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
            maxLength={200}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />
        </div>

        <div>
          <label
            htmlFor="job-description"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Mô tả công việc
          </label>
          <textarea
            id="job-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
            maxLength={10000}
            rows={4}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />
        </div>

        <div>
          <label
            htmlFor="job-requirements"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Yêu cầu
          </label>
          <textarea
            id="job-requirements"
            value={requirements}
            onChange={(event) => setRequirements(event.target.value)}
            required
            maxLength={10000}
            rows={4}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="job-location"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Địa điểm
            </label>
            <input
              id="job-location"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              maxLength={150}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div>
            <label
              htmlFor="employment-type"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Loại hình
            </label>
            <input
              id="employment-type"
              value={employmentType}
              onChange={(event) => setEmploymentType(event.target.value)}
              maxLength={50}
              placeholder="Full-time"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>
        </div>

        {editingJobId && (
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
            />
            Công việc đang hoạt động
          </label>
        )}

        {message && (
          <p className="rounded-lg bg-slate-100 p-3 text-sm text-slate-700">
            {message}
          </p>
        )}

        <div className="flex gap-3">
          <button
            type="submit"
            disabled={isSaving}
            className="flex-1 rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:opacity-60"
          >
            {isSaving
              ? 'Đang lưu...'
              : editingJobId
                ? 'Cập nhật việc làm'
                : 'Tạo việc làm'}
          </button>

          {editingJobId && (
            <button
              type="button"
              onClick={resetForm}
              className="rounded-lg border border-slate-300 px-4 py-2 font-medium text-slate-700 hover:bg-slate-50"
            >
              Hủy sửa
            </button>
          )}
        </div>
      </form>

      <div className="mt-8">
        <h4 className="font-semibold text-slate-900">
          Việc làm của doanh nghiệp
        </h4>

        {isLoading ? (
          <p className="mt-3 text-sm text-slate-600">
            Đang tải việc làm...
          </p>
        ) : jobs.length === 0 ? (
          <p className="mt-3 text-sm text-slate-600">
            Chưa có việc làm nào.
          </p>
        ) : (
          <div className="mt-3 space-y-3">
            {jobs.map((job) => (
              <article
                key={job.id}
                className="rounded-xl border border-slate-200 p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h5 className="font-semibold text-slate-900">
                      {job.title}
                    </h5>
                    <p
                      className={`mt-1 text-sm font-medium ${
                        job.is_active
                          ? 'text-emerald-600'
                          : 'text-slate-500'
                      }`}
                    >
                      {job.is_active ? 'Đang tuyển' : 'Đã tạm dừng'}
                    </p>
                  </div>

                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => startEditing(job)}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
                    >
                      Sửa
                    </button>
                    <button
                      type="button"
                      onClick={() => loadApplications(job.id)}
                      disabled={isLoadingApplications}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                    >
                      {applicationsJobId === job.id
                        ? 'Ẩn ứng viên'
                        : 'Xem ứng viên'}
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleJobStatus(job)}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
                    >
                      {job.is_active ? 'Tạm dừng' : 'Mở lại'}
                    </button>
                  </div>
                </div>

                {applicationsJobId === job.id && (
                  <div className="mt-4 border-t border-slate-200 pt-4">
                    <h6 className="text-sm font-semibold text-slate-900">
                      Ứng viên đã ứng tuyển
                    </h6>
                    {applications.length === 0 ? (
                      <p className="mt-2 text-sm text-slate-600">
                        Chưa có ứng viên nào.
                      </p>
                    ) : (
                      <div className="mt-2 space-y-2">
                        {applications.map((application) => (
                          <div
                            key={application.id}
                            className="rounded-lg bg-slate-50 p-3 text-sm"
                          >
                            <p className="font-medium text-slate-900">
                              {application.full_name}
                            </p>
                            <p className="mt-1 text-slate-600">
                              {application.email}
                            </p>
                            <p className="mt-1 text-slate-600">
                              {application.location ?? 'Chưa có địa điểm'}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default EmployerJobs