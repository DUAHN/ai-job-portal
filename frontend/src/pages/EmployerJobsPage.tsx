import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import { ApiError, apiFetch } from '../lib/api'
import {
  APPLICATION_STATUSES,
  getStatusDisplay,
  type ApplicationStatus,
} from '../lib/applicationStatus'
import {
  collectErrors,
  fieldClassName,
  validateRequired,
  type FieldErrors,
} from '../lib/validation'
import FieldError from '../components/FieldError'
import type { EmployerApplication, EmployerJob, JobOptions } from '../types'

// Trang nhà tuyển dụng đăng tin, sửa tin và xem ứng viên đã ứng tuyển.
function EmployerJobsPage() {
  const { token } = useAuth()

  const [jobs, setJobs] = useState<EmployerJob[]>([])
  const [editingJobId, setEditingJobId] = useState<number | null>(null)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [requirements, setRequirements] = useState('')
  const [location, setLocation] = useState('')
  const [employmentType, setEmploymentType] = useState('')
  const [isActive, setIsActive] = useState(true)

  const [jobOptions, setJobOptions] = useState<JobOptions>({
    locations: [],
    employment_types: [],
  })

  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [needsProfile, setNeedsProfile] = useState(false)

  // Bật khi tin đang sửa có địa điểm hoặc loại hình cũ không còn hợp lệ.
  const [hasLegacyValue, setHasLegacyValue] = useState(false)
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})

  const [applicationsJobId, setApplicationsJobId] = useState<number | null>(
    null,
  )
  const [applications, setApplications] = useState<EmployerApplication[]>([])
  const [isLoadingApplications, setIsLoadingApplications] = useState(false)
  const [updatingApplicationId, setUpdatingApplicationId] = useState<
    number | null
  >(null)

  const loadJobs = useCallback(async () => {
    if (!token) {
      return
    }

    const data = await apiFetch<EmployerJob[]>('/employer/jobs', { token })
    setJobs(data)
  }, [token])

  useEffect(() => {
    let isCancelled = false

    async function loadInitialJobs() {
      setIsLoading(true)

      try {
        await loadJobs()
      } catch (error) {
        if (isCancelled) {
          return
        }

        // 409 nghĩa là chưa tạo hồ sơ doanh nghiệp.
        if (error instanceof ApiError && error.status === 409) {
          setNeedsProfile(true)
        } else {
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

    void loadInitialJobs()

    return () => {
      isCancelled = true
    }
  }, [loadJobs])

  useEffect(() => {
    let isCancelled = false

    async function loadJobOptions() {
      try {
        const data = await apiFetch<JobOptions>('/job-options')

        if (!isCancelled) {
          setJobOptions(data)
        }
      } catch {
        // Không tải được danh sách thì để dropdown rỗng, form vẫn dùng được
        // vì địa điểm và loại hình không bắt buộc.
        if (!isCancelled) {
          setJobOptions({ locations: [], employment_types: [] })
        }
      }
    }

    void loadJobOptions()

    return () => {
      isCancelled = true
    }
  }, [])

  function resetForm() {
    setEditingJobId(null)
    setTitle('')
    setDescription('')
    setRequirements('')
    setLocation('')
    setEmploymentType('')
    setIsActive(true)
    setHasLegacyValue(false)
    setFieldErrors({})
  }

  function startEditing(job: EmployerJob) {
    // Tin cũ có thể chứa địa điểm hoặc loại hình nhập tay, không nằm trong
    // dropdown. Khi đó bỏ trống để nhà tuyển dụng chọn lại.
    const storedLocation = job.location ?? ''
    const storedEmploymentType = job.employment_type ?? ''
    const isKnownLocation =
      storedLocation === '' || jobOptions.locations.includes(storedLocation)
    const isKnownEmploymentType =
      storedEmploymentType === '' ||
      jobOptions.employment_types.includes(storedEmploymentType)

    setEditingJobId(job.id)
    setTitle(job.title)
    setDescription(job.description)
    setRequirements(job.requirements)
    setLocation(isKnownLocation ? storedLocation : '')
    setEmploymentType(isKnownEmploymentType ? storedEmploymentType : '')
    setIsActive(job.is_active)
    setHasLegacyValue(!isKnownLocation || !isKnownEmploymentType)
    setFieldErrors({})
    setErrorMessage('')
    setSuccessMessage('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage('')
    setSuccessMessage('')

    const errors = collectErrors({
      title: validateRequired(title, 'Tiêu đề'),
      description: validateRequired(description, 'Mô tả công việc'),
      requirements: validateRequired(requirements, 'Yêu cầu ứng viên'),
    })

    setFieldErrors(errors)

    if (Object.keys(errors).length > 0) {
      return
    }

    setIsSaving(true)

    const jobData = {
      title: title.trim(),
      description: description.trim(),
      requirements: requirements.trim(),
      location: location.trim() || null,
      employment_type: employmentType.trim() || null,
    }

    try {
      await apiFetch(
        editingJobId ? `/employer/jobs/${editingJobId}` : '/employer/jobs',
        {
          method: editingJobId ? 'PUT' : 'POST',
          body: editingJobId ? { ...jobData, is_active: isActive } : jobData,
          token,
        },
      )

      const message = editingJobId
        ? 'Đã cập nhật tin tuyển dụng.'
        : 'Đã tạo tin tuyển dụng mới.'

      resetForm()
      await loadJobs()
      setSuccessMessage(message)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể lưu tin tuyển dụng.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function toggleApplications(jobId: number) {
    if (applicationsJobId === jobId) {
      setApplicationsJobId(null)
      setApplications([])
      return
    }

    setIsLoadingApplications(true)
    setErrorMessage('')

    try {
      const data = await apiFetch<EmployerApplication[]>(
        `/employer/jobs/${jobId}/applications`,
        { token },
      )

      setApplicationsJobId(jobId)
      setApplications(data)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể tải danh sách ứng viên.',
      )
    } finally {
      setIsLoadingApplications(false)
    }
  }

  async function changeApplicationStatus(
    applicationId: number,
    nextStatus: ApplicationStatus,
  ) {
    setUpdatingApplicationId(applicationId)
    setErrorMessage('')
    setSuccessMessage('')

    try {
      await apiFetch(`/employer/applications/${applicationId}/status`, {
        method: 'PUT',
        body: { status: nextStatus },
        token,
      })

      // Nhãn trạng thái đổi ngay tại chỗ nên không cần thông báo riêng.
      setApplications((current) =>
        current.map((application) =>
          application.id === applicationId
            ? { ...application, status: nextStatus }
            : application,
        ),
      )
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể cập nhật trạng thái đơn ứng tuyển.',
      )
    } finally {
      setUpdatingApplicationId(null)
    }
  }

  async function toggleJobStatus(job: EmployerJob) {
    setErrorMessage('')
    setSuccessMessage('')

    // Tin cũ có thể chứa giá trị nhập tay mà backend không còn chấp nhận.
    // Bỏ trống các giá trị đó để thao tác tạm dừng / mở lại không bị lỗi.
    const isKnownLocation =
      !job.location || jobOptions.locations.includes(job.location)
    const isKnownEmploymentType =
      !job.employment_type ||
      jobOptions.employment_types.includes(job.employment_type)

    try {
      await apiFetch(`/employer/jobs/${job.id}`, {
        method: 'PUT',
        body: {
          title: job.title,
          description: job.description,
          requirements: job.requirements,
          location: isKnownLocation ? job.location : null,
          employment_type: isKnownEmploymentType ? job.employment_type : null,
          is_active: !job.is_active,
        },
        token,
      })

      await loadJobs()

      const baseMessage = job.is_active
        ? 'Đã tạm dừng tin tuyển dụng.'
        : 'Đã mở lại tin tuyển dụng.'

      setSuccessMessage(
        isKnownLocation && isKnownEmploymentType
          ? baseMessage
          : `${baseMessage} Địa điểm hoặc loại hình cũ đã được xóa, hãy bấm Sửa để chọn lại.`,
      )
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể thay đổi trạng thái tin tuyển dụng.',
      )
    }
  }

  if (needsProfile) {
    return (
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">
          Quản lý tin tuyển dụng
        </h1>
        <div className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-800">
          <p>Bạn cần tạo hồ sơ doanh nghiệp trước khi đăng tin tuyển dụng.</p>
          <Link
            to="/profile"
            className="mt-2 inline-block font-semibold text-amber-900 hover:underline"
          >
            Tạo hồ sơ doanh nghiệp ngay
          </Link>
        </div>
      </section>
    )
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">
          {editingJobId ? 'Sửa tin tuyển dụng' : 'Đăng tin tuyển dụng'}
        </h1>

        <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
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
              maxLength={200}
              aria-invalid={Boolean(fieldErrors.title)}
              className={fieldClassName(Boolean(fieldErrors.title))}
            />
            <FieldError message={fieldErrors.title} />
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
              maxLength={10000}
              rows={5}
              aria-invalid={Boolean(fieldErrors.description)}
              className={fieldClassName(Boolean(fieldErrors.description))}
            />
            <FieldError message={fieldErrors.description} />
          </div>

          <div>
            <label
              htmlFor="job-requirements"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Yêu cầu ứng viên
            </label>
            <textarea
              id="job-requirements"
              value={requirements}
              onChange={(event) => setRequirements(event.target.value)}
              maxLength={10000}
              rows={5}
              aria-invalid={Boolean(fieldErrors.requirements)}
              className={fieldClassName(Boolean(fieldErrors.requirements))}
            />
            <FieldError message={fieldErrors.requirements} />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="job-location"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Địa điểm
              </label>
              <select
                id="job-location"
                value={location}
                onChange={(event) => setLocation(event.target.value)}
                className={fieldClassName(false)}
              >
                <option value="">Không yêu cầu địa điểm</option>
                {jobOptions.locations.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="job-employment-type"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Loại hình
              </label>
              <select
                id="job-employment-type"
                value={employmentType}
                onChange={(event) => setEmploymentType(event.target.value)}
                className={fieldClassName(false)}
              >
                <option value="">Chưa xác định loại hình</option>
                {jobOptions.employment_types.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {hasLegacyValue && (
            <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
              Tin này có địa điểm hoặc loại hình được nhập tay từ trước và
              không còn nằm trong danh sách. Vui lòng chọn lại trước khi lưu.
            </p>
          )}

          {editingJobId !== null && (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={isActive}
                onChange={(event) => setIsActive(event.target.checked)}
                className="h-4 w-4 rounded border-slate-300"
              />
              Đang tuyển (bỏ chọn để tạm dừng)
            </label>
          )}

          {errorMessage && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {errorMessage}
            </p>
          )}

          {successMessage && (
            <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">
              {successMessage}
            </p>
          )}

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={isSaving}
              className="rounded-lg bg-blue-700 px-6 py-2.5 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSaving
                ? 'Đang lưu...'
                : editingJobId
                  ? 'Lưu thay đổi'
                  : 'Đăng tin'}
            </button>

            {editingJobId !== null && (
              <button
                type="button"
                onClick={resetForm}
                className="rounded-lg border border-slate-300 px-6 py-2.5 font-medium text-slate-700 hover:bg-slate-50"
              >
                Hủy sửa
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <h2 className="text-xl font-bold text-slate-900">
          Tin tuyển dụng của doanh nghiệp
        </h2>

        {isLoading ? (
          <p className="mt-4 text-slate-600">Đang tải...</p>
        ) : jobs.length === 0 ? (
          <p className="mt-4 text-slate-600">
            Doanh nghiệp chưa có tin tuyển dụng nào.
          </p>
        ) : (
          <div className="mt-5 space-y-3">
            {jobs.map((job) => (
              <article
                key={job.id}
                className="rounded-xl border border-slate-200 p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <h3 className="font-semibold text-slate-900">{job.title}</h3>

                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      job.is_active
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {job.is_active ? 'Đang tuyển' : 'Đã tạm dừng'}
                  </span>
                </div>

                <p className="mt-2 text-sm text-slate-600">
                  {job.location ?? 'Không yêu cầu địa điểm'}
                  {' · '}
                  {job.employment_type ?? 'Chưa xác định loại hình'}
                </p>

                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => startEditing(job)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Sửa
                  </button>

                  <button
                    type="button"
                    onClick={() => toggleJobStatus(job)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                  >
                    {job.is_active ? 'Tạm dừng' : 'Mở lại'}
                  </button>

                  <button
                    type="button"
                    onClick={() => toggleApplications(job.id)}
                    disabled={isLoadingApplications}
                    className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
                  >
                    {applicationsJobId === job.id
                      ? 'Ẩn ứng viên'
                      : 'Xem ứng viên'}
                  </button>
                </div>

                {applicationsJobId === job.id && (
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
                        {applications.map((application) => (
                          <li
                            key={application.id}
                            className="rounded-lg bg-white p-3 text-sm"
                          >
                            <div className="flex flex-wrap items-start justify-between gap-2">
                              <div>
                                <p className="font-medium text-slate-900">
                                  {application.full_name}
                                </p>
                                <p className="text-slate-600">
                                  {application.email}
                                </p>
                                <p className="text-slate-600">
                                  {application.location ??
                                    'Chưa cập nhật địa điểm'}
                                </p>
                              </div>

                              <span
                                className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${
                                  getStatusDisplay(application.status)
                                    .badgeClassName
                                }`}
                              >
                                {
                                  getStatusDisplay(application.status)
                                    .employerLabel
                                }
                              </span>
                            </div>

                            <div className="mt-3 flex flex-wrap gap-2">
                              {APPLICATION_STATUSES.filter(
                                (option) => option !== application.status,
                              ).map((option) => (
                                <button
                                  key={option}
                                  type="button"
                                  onClick={() =>
                                    changeApplicationStatus(
                                      application.id,
                                      option,
                                    )
                                  }
                                  disabled={
                                    updatingApplicationId === application.id
                                  }
                                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
                                >
                                  {
                                    getStatusDisplay(option)
                                      .employerLabel
                                  }
                                </button>
                              ))}
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

export default EmployerJobsPage
