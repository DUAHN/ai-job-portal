import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import JobMatchCard from '../components/JobMatchCard'
import MatchExplanation from '../components/MatchExplanation'
import { useAuth } from '../auth/useAuth'
import { ApiError, apiFetch } from '../lib/api'
import type {
  CandidateApplication,
  JobMatch,
  JobMatchExplanation,
  PublicJob,
} from '../types'

// Trang chi tiết một việc làm, kèm nút ứng tuyển cho ứng viên.
function JobDetailPage() {
  const { jobId } = useParams<{ jobId: string }>()
  const { currentUser, token } = useAuth()

  const [job, setJob] = useState<PublicJob | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [hasApplied, setHasApplied] = useState(false)
  const [isApplying, setIsApplying] = useState(false)
  const [applicationError, setApplicationError] = useState('')
  const [needsProfile, setNeedsProfile] = useState(false)

  const [match, setMatch] = useState<JobMatch | null>(null)
  const [isMatchLoading, setIsMatchLoading] = useState(false)
  const [isRerunningMatch, setIsRerunningMatch] = useState(false)
  const [matchError, setMatchError] = useState('')
  const [needsCV, setNeedsCV] = useState(false)
  const [needsProfileForMatch, setNeedsProfileForMatch] = useState(false)

  const [explanation, setExplanation] = useState<JobMatchExplanation | null>(
    null,
  )
  const [isExplanationLoading, setIsExplanationLoading] = useState(false)
  const [isRegeneratingExplanation, setIsRegeneratingExplanation] =
    useState(false)
  const [explanationError, setExplanationError] = useState('')

  const isCandidate = currentUser?.role === 'candidate'

  useEffect(() => {
    let isCancelled = false

    async function loadJob() {
      setIsLoading(true)
      setLoadError('')

      try {
        const data = await apiFetch<PublicJob>(`/jobs/${jobId}`)

        if (!isCancelled) {
          setJob(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        if (error instanceof ApiError && error.status === 404) {
          setLoadError(
            'Không tìm thấy công việc này. Có thể tin tuyển dụng đã bị tạm dừng hoặc gỡ bỏ.',
          )
        } else {
          setLoadError(
            error instanceof Error
              ? error.message
              : 'Không thể tải chi tiết việc làm.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadJob()

    return () => {
      isCancelled = true
    }
  }, [jobId])

  useEffect(() => {
    let isCancelled = false

    async function loadApplicationState() {
      if (!token || !isCandidate || !jobId) {
        setHasApplied(false)
        return
      }

      try {
        const applications = await apiFetch<CandidateApplication[]>(
          '/candidate/applications',
          { token },
        )

        if (!isCancelled) {
          setHasApplied(
            applications.some(
              (application) => application.job_id === Number(jobId),
            ),
          )
        }
      } catch {
        if (!isCancelled) {
          setHasApplied(false)
        }
      }
    }

    void loadApplicationState()

    return () => {
      isCancelled = true
    }
  }, [isCandidate, jobId, token])

  // Ứng viên đã đăng nhập thì lấy luôn điểm phù hợp của tin đang xem.
  useEffect(() => {
    let isCancelled = false

    async function loadMatch() {
      if (!token || !isCandidate || !jobId) {
        setMatch(null)
        return
      }

      setIsMatchLoading(true)
      setMatchError('')
      setNeedsCV(false)
      setNeedsProfileForMatch(false)

      try {
        const data = await apiFetch<JobMatch>(
          `/candidate/jobs/${jobId}/match`,
          { token },
        )

        if (!isCancelled) {
          setMatch(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        setMatch(null)

        // 404 ở đây nghĩa là chưa có CV nào, 409 là chưa tạo hồ sơ.
        if (error instanceof ApiError && error.status === 404) {
          setNeedsCV(true)
        } else if (error instanceof ApiError && error.status === 409) {
          setNeedsProfileForMatch(true)
        } else {
          setMatchError(
            error instanceof Error
              ? error.message
              : 'Không thể chấm điểm phù hợp.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsMatchLoading(false)
        }
      }
    }

    void loadMatch()

    return () => {
      isCancelled = true
    }
  }, [isCandidate, jobId, token])

  // Có điểm rồi mới lấy lời giải thích, để điểm hiện ngay không phải chờ AI.
  // Điểm đã có lời giải thích lưu sẵn thì dùng luôn, không gọi thêm API.
  // Chấm lại điểm sẽ chạy lại phần này.
  useEffect(() => {
    let isCancelled = false

    async function loadExplanation() {
      setExplanationError('')

      if (!token || !jobId || !match) {
        setExplanation(null)
        return
      }

      if (match.explanation) {
        setExplanation({
          job_id: match.job_id,
          status: 'ready',
          explanation: match.explanation,
          message: null,
        })
        return
      }

      setIsExplanationLoading(true)

      try {
        const data = await apiFetch<JobMatchExplanation>(
          `/candidate/jobs/${jobId}/match/explanation`,
          { token },
        )

        if (!isCancelled) {
          setExplanation(data)
        }
      } catch {
        if (!isCancelled) {
          setExplanation(null)
          setExplanationError('Không thể tải lời giải thích.')
        }
      } finally {
        if (!isCancelled) {
          setIsExplanationLoading(false)
        }
      }
    }

    void loadExplanation()

    return () => {
      isCancelled = true
    }
  }, [jobId, match, token])

  // Nhờ AI viết lại lời giải thích cho tin đang xem.
  async function handleRegenerateExplanation() {
    if (!token || !jobId || isRegeneratingExplanation) {
      return
    }

    setIsRegeneratingExplanation(true)
    setExplanationError('')

    try {
      const data = await apiFetch<JobMatchExplanation>(
        `/candidate/jobs/${jobId}/match/explanation`,
        { method: 'POST', token },
      )

      setExplanation(data)
    } catch {
      setExplanationError('Không thể tạo lại lời giải thích.')
    } finally {
      setIsRegeneratingExplanation(false)
    }
  }

  // Chấm lại điểm cho tin đang xem, dùng khi tin vừa được sửa nội dung.
  async function handleRerunMatch() {
    if (!token || !jobId || isRerunningMatch) {
      return
    }

    setIsRerunningMatch(true)
    setMatchError('')

    try {
      const data = await apiFetch<JobMatch>(
        `/candidate/jobs/${jobId}/match`,
        { method: 'POST', token },
      )

      setMatch(data)
    } catch (error) {
      setMatchError(
        error instanceof Error ? error.message : 'Không thể chấm lại điểm.',
      )
    } finally {
      setIsRerunningMatch(false)
    }
  }

  async function handleApply() {
    if (!token || !jobId) {
      return
    }

    setIsApplying(true)
    setApplicationError('')
    setNeedsProfile(false)

    try {
      await apiFetch(`/candidate/applications/${jobId}`, {
        method: 'POST',
        token,
      })

      setHasApplied(true)
    } catch (error) {
      // Backend trả 409 khi ứng viên chưa tạo hồ sơ hoặc đã ứng tuyển rồi.
      if (error instanceof ApiError && error.status === 409) {
        if (error.message.includes('hồ sơ')) {
          setNeedsProfile(true)
        }

        setApplicationError(error.message)
      } else {
        setApplicationError(
          error instanceof Error ? error.message : 'Không thể ứng tuyển.',
        )
      }
    } finally {
      setIsApplying(false)
    }
  }

  if (isLoading) {
    return (
      <p className="rounded-2xl bg-white p-6 text-slate-600 shadow">
        Đang tải chi tiết việc làm...
      </p>
    )
  }

  if (loadError || !job) {
    return (
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {loadError || 'Không tìm thấy công việc.'}
        </p>
        <Link
          to="/jobs"
          className="mt-4 inline-block rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Quay lại danh sách việc làm
        </Link>
      </section>
    )
  }

  return (
    <section className="rounded-2xl bg-white p-6 shadow-lg">
      <Link
        to="/jobs"
        className="text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        ← Quay lại danh sách việc làm
      </Link>

      <h1 className="mt-4 text-2xl font-bold text-slate-900">{job.title}</h1>
      <p className="mt-1 font-medium text-blue-700">{job.company_name}</p>

      <div className="mt-4 flex flex-wrap gap-2 text-sm">
        <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-700">
          {job.location ?? 'Không yêu cầu địa điểm'}
        </span>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-700">
          {job.employment_type ?? 'Chưa xác định loại hình'}
        </span>
      </div>

      <div className="mt-6 space-y-5 text-sm text-slate-700">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Mô tả</h2>
          <p className="mt-1 whitespace-pre-line">{job.description}</p>
        </div>
        <div>
          <h2 className="text-base font-semibold text-slate-900">Yêu cầu</h2>
          <p className="mt-1 whitespace-pre-line">{job.requirements}</p>
        </div>
      </div>

      {isCandidate && (
        <JobMatchCard
          match={match}
          isLoading={isMatchLoading}
          isRerunning={isRerunningMatch}
          errorMessage={matchError}
          needsCV={needsCV}
          needsProfile={needsProfileForMatch}
          onRerun={handleRerunMatch}
          explanationSlot={
            <MatchExplanation
              explanation={explanation}
              isLoading={isExplanationLoading}
              isRegenerating={isRegeneratingExplanation}
              errorMessage={explanationError}
              onRegenerate={handleRegenerateExplanation}
            />
          }
        />
      )}

      <div className="mt-6 border-t border-slate-200 pt-6">
        {!currentUser ? (
          <p className="text-sm text-slate-600">
            Bạn cần{' '}
            <Link
              to="/login"
              state={{ from: `/jobs/${job.id}` }}
              className="font-semibold text-blue-700 hover:underline"
            >
              đăng nhập bằng tài khoản ứng viên
            </Link>{' '}
            để ứng tuyển.
          </p>
        ) : !isCandidate ? (
          <p className="text-sm text-slate-600">
            Chỉ tài khoản ứng viên mới có thể ứng tuyển.
          </p>
        ) : (
          <>
            <button
              type="button"
              onClick={handleApply}
              disabled={isApplying || hasApplied}
              className="w-full rounded-lg bg-blue-700 px-4 py-2.5 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400 sm:w-auto sm:px-8"
            >
              {hasApplied
                ? 'Đã ứng tuyển'
                : isApplying
                  ? 'Đang ứng tuyển...'
                  : 'Ứng tuyển'}
            </button>

            {hasApplied && (
              <p className="mt-3 text-sm text-slate-600">
                Bạn có thể xem lại hoặc hủy đơn ở trang{' '}
                <Link
                  to="/candidate/applications"
                  className="font-semibold text-blue-700 hover:underline"
                >
                  Đã ứng tuyển
                </Link>
                .
              </p>
            )}

            {applicationError && (
              <div className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                <p>{applicationError}</p>

                {needsProfile && (
                  <Link
                    to="/profile"
                    className="mt-2 inline-block font-semibold text-red-800 hover:underline"
                  >
                    Tạo hồ sơ ứng viên ngay
                  </Link>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </section>
  )
}

export default JobDetailPage
