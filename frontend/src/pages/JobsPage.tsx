import { useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import { apiFetch } from '../lib/api'
import type {
  CandidateApplication,
  JobFilterOptions,
  PublicJob,
  PublicJobPage,
} from '../types'

const inputClassName =
  'w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100'

// Gom các tham số lọc thành chuỗi query gửi lên backend.
function buildJobsQuery(params: URLSearchParams): string {
  const query = new URLSearchParams()

  const keyword = params.get('q')?.trim()
  const location = params.get('location')?.trim()
  const employmentType = params.get('employment_type')?.trim()
  const page = params.get('page')?.trim()

  if (keyword) {
    query.set('q', keyword)
  }

  if (location) {
    query.set('location', location)
  }

  if (employmentType) {
    query.set('employment_type', employmentType)
  }

  if (page && page !== '1') {
    query.set('page', page)
  }

  const queryString = query.toString()

  return queryString ? `?${queryString}` : ''
}

// Danh sách việc làm đang tuyển, có tìm kiếm, lọc và phân trang.
function JobsPage() {
  const { currentUser, token } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()

  const [jobPage, setJobPage] = useState<PublicJobPage | null>(null)
  const [filterOptions, setFilterOptions] = useState<JobFilterOptions>({
    locations: [],
    employment_types: [],
  })
  const [appliedJobIds, setAppliedJobIds] = useState<number[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')

  const activeKeyword = searchParams.get('q') ?? ''
  const activeLocation = searchParams.get('location') ?? ''
  const activeEmploymentType = searchParams.get('employment_type') ?? ''
  const hasActiveFilter = Boolean(
    activeKeyword || activeLocation || activeEmploymentType,
  )

  const queryString = buildJobsQuery(searchParams)

  useEffect(() => {
    let isCancelled = false

    async function loadJobs() {
      setIsLoading(true)
      setErrorMessage('')

      try {
        const data = await apiFetch<PublicJobPage>(`/jobs${queryString}`)

        if (!isCancelled) {
          setJobPage(data)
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
  }, [queryString])

  useEffect(() => {
    let isCancelled = false

    async function loadFilterOptions() {
      try {
        const data = await apiFetch<JobFilterOptions>('/jobs/filters')

        if (!isCancelled) {
          setFilterOptions(data)
        }
      } catch {
        // Không có bộ lọc vẫn xem được danh sách, nên bỏ qua lỗi này.
        if (!isCancelled) {
          setFilterOptions({ locations: [], employment_types: [] })
        }
      }
    }

    void loadFilterOptions()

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

  // Đổi một tham số lọc và luôn quay về trang đầu.
  function updateFilter(name: string, value: string) {
    const next = new URLSearchParams(searchParams)

    if (value) {
      next.set(name, value)
    } else {
      next.delete(name)
    }

    next.delete('page')
    setSearchParams(next)
  }

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const formData = new FormData(event.currentTarget)
    updateFilter('q', String(formData.get('q') ?? '').trim())
  }

  function clearFilters() {
    setSearchParams(new URLSearchParams())
  }

  function goToPage(nextPage: number) {
    const next = new URLSearchParams(searchParams)

    if (nextPage <= 1) {
      next.delete('page')
    } else {
      next.set('page', String(nextPage))
    }

    setSearchParams(next)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const jobs: PublicJob[] = jobPage?.items ?? []
  const currentPage = jobPage?.page ?? 1
  const totalPages = jobPage?.total_pages ?? 1

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-700">
          Cơ hội nghề nghiệp
        </p>
        <h1 className="mt-1 text-2xl font-bold text-slate-900">
          Việc làm đang tuyển
        </h1>

        <form onSubmit={handleSearch} className="mt-5 space-y-3">
          <div className="flex flex-wrap gap-3">
            {/* key gắn theo từ khóa đang áp dụng để ô tìm kiếm tự khớp lại
                khi người dùng bấm Back hoặc Xóa bộ lọc. */}
            <input
              key={activeKeyword}
              name="q"
              type="search"
              defaultValue={activeKeyword}
              placeholder="Tìm theo tên công việc, kỹ năng hoặc doanh nghiệp"
              maxLength={200}
              aria-label="Từ khóa tìm kiếm"
              className={`${inputClassName} min-w-60 flex-1`}
            />
            <button
              type="submit"
              className="rounded-lg bg-blue-700 px-6 py-2 font-semibold text-white hover:bg-blue-800"
            >
              Tìm kiếm
            </button>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="filter-location"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Địa điểm
              </label>
              <select
                id="filter-location"
                value={activeLocation}
                onChange={(event) =>
                  updateFilter('location', event.target.value)
                }
                className={inputClassName}
              >
                <option value="">Tất cả địa điểm</option>
                {filterOptions.locations.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="filter-employment-type"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Loại hình
              </label>
              <select
                id="filter-employment-type"
                value={activeEmploymentType}
                onChange={(event) =>
                  updateFilter('employment_type', event.target.value)
                }
                className={inputClassName}
              >
                <option value="">Tất cả loại hình</option>
                {filterOptions.employment_types.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {hasActiveFilter && (
            <button
              type="button"
              onClick={clearFilters}
              className="text-sm font-medium text-slate-600 hover:text-slate-900 hover:underline"
            >
              Xóa bộ lọc
            </button>
          )}
        </form>
      </section>

      <section className="rounded-2xl bg-white p-6 shadow-lg">
        {isLoading ? (
          <p className="text-slate-600">Đang tải việc làm...</p>
        ) : errorMessage ? (
          <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {errorMessage}
          </p>
        ) : jobs.length === 0 ? (
          <div className="text-slate-600">
            <p>
              {hasActiveFilter
                ? 'Không tìm thấy công việc nào khớp với tìm kiếm của bạn.'
                : 'Hiện chưa có công việc đang tuyển.'}
            </p>

            {hasActiveFilter && (
              <button
                type="button"
                onClick={clearFilters}
                className="mt-3 rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Xóa bộ lọc
              </button>
            )}
          </div>
        ) : (
          <>
            <p className="mb-4 text-sm text-slate-600">
              Tìm thấy {jobPage?.total ?? 0} công việc
              {totalPages > 1 && ` · Trang ${currentPage}/${totalPages}`}
            </p>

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

            {totalPages > 1 && (
              <div className="mt-6 flex items-center justify-center gap-3">
                <button
                  type="button"
                  onClick={() => goToPage(currentPage - 1)}
                  disabled={currentPage <= 1}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Trang trước
                </button>

                <span className="text-sm text-slate-600">
                  {currentPage} / {totalPages}
                </span>

                <button
                  type="button"
                  onClick={() => goToPage(currentPage + 1)}
                  disabled={currentPage >= totalPages}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Trang sau
                </button>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  )
}

export default JobsPage
