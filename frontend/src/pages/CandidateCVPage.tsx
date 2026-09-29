import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import CVClassificationCard from '../components/CVClassificationCard'
import CVExtractionCard from '../components/CVExtractionCard'
import FieldError from '../components/FieldError'
import JobRecommendationCard from '../components/JobRecommendationCard'
import { useAuth } from '../auth/useAuth'
import { ApiError, apiDownload, apiFetch, apiUpload } from '../lib/api'
import {
  CV_ACCEPT,
  CV_MAX_SIZE_MB,
  formatFileSize,
  getCVFileError,
  getCVStatusDisplay,
} from '../lib/cvFile'
import type {
  CandidateCV,
  CVClassification,
  CVExtraction,
  IndustryFilter,
  JobRecommendation,
  JobRecommendationList,
} from '../types'

// Hiển thị ngày giờ theo định dạng Việt Nam.

// Số việc làm gợi ý mỗi trang.
const RECOMMENDATION_PAGE_SIZE = 10

// Đường dẫn API gợi ý kèm trang cần xem.
function buildRecommendationPath(page: number): string {
  return `/candidate/job-recommendations?page=${page}&page_size=${RECOMMENDATION_PAGE_SIZE}`
}

function formatDateTime(value: string): string {
  return new Date(value).toLocaleString('vi-VN')
}

// Trang quản lý CV của ứng viên: tải lên, xem nội dung đã đọc, tải về, xóa.
function CandidateCVPage() {
  const { token } = useAuth()
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [cv, setCV] = useState<CandidateCV | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isUploading, setIsUploading] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [needsProfile, setNeedsProfile] = useState(false)
  const [fileError, setFileError] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // Chỉ theo dõi id của CV để không gọi lại API khi các trường khác đổi.
  const cvId = cv?.id ?? null

  // Tải CV mới lên thì id nhiều khi vẫn trùng id cũ, nên cần một khóa
  // riêng để buộc hai khối trích xuất và gợi ý tải lại dữ liệu mới.
  const [reloadKey, setReloadKey] = useState(0)

  const [extraction, setExtraction] = useState<CVExtraction | null>(null)
  const [isExtractionLoading, setIsExtractionLoading] = useState(false)
  const [isRerunning, setIsRerunning] = useState(false)
  const [extractionError, setExtractionError] = useState('')

  const [classification, setClassification] =
    useState<CVClassification | null>(null)
  const [isClassificationLoading, setIsClassificationLoading] =
    useState(false)
  const [isReclassifying, setIsReclassifying] = useState(false)
  const [classificationError, setClassificationError] = useState('')

  const [recommendations, setRecommendations] = useState<JobRecommendation[]>(
    [],
  )
  const [industryFilter, setIndustryFilter] = useState<IndustryFilter | null>(
    null,
  )
  const [isRecommendationLoading, setIsRecommendationLoading] =
    useState(false)
  const [isRefreshingRecommendations, setIsRefreshingRecommendations] =
    useState(false)
  const [recommendationError, setRecommendationError] = useState('')
  // Trang đang xem của danh sách gợi ý, gắn với CV đang có (id và reloadKey):
  // tải CV khác thì tự quay về trang đầu. Kèm thông tin phân trang backend trả về.
  const [recommendationPageState, setRecommendationPageState] = useState<{
    cvKey: string
    page: number
  }>({ cvKey: '', page: 1 })
  const [recommendationPaging, setRecommendationPaging] = useState({
    total: 0,
    pageSize: RECOMMENDATION_PAGE_SIZE,
    totalPages: 1,
  })

  const cvKey = `${cvId}-${reloadKey}`
  const recommendationPage =
    recommendationPageState.cvKey === cvKey ? recommendationPageState.page : 1

  function setRecommendationPage(page: number) {
    setRecommendationPageState({ cvKey, page })
  }

  useEffect(() => {
    let isCancelled = false

    async function loadCV() {
      if (!token) {
        return
      }

      setIsLoading(true)
      setErrorMessage('')
      setNeedsProfile(false)

      try {
        const data = await apiFetch<CandidateCV>('/candidate/cv', { token })

        if (!isCancelled) {
          setCV(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        // 404 nghĩa là chưa tải CV nào, không phải lỗi.
        if (error instanceof ApiError && error.status === 404) {
          setCV(null)
        } else if (error instanceof ApiError && error.status === 409) {
          setNeedsProfile(true)
        } else {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải thông tin CV.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadCV()

    return () => {
      isCancelled = true
    }
  }, [token])

  // Mỗi khi CV thay đổi thì lấy lại kết quả trích xuất tương ứng.
  useEffect(() => {
    let isCancelled = false

    async function loadExtraction() {
      if (!token || !cvId) {
        return
      }

      setIsExtractionLoading(true)
      setExtractionError('')

      try {
        const data = await apiFetch<CVExtraction>(
          '/candidate/cv/extraction',
          { token },
        )

        if (!isCancelled) {
          setExtraction(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        setExtraction(null)

        // 404 nghĩa là CV chưa được trích xuất, không phải lỗi.
        if (!(error instanceof ApiError && error.status === 404)) {
          setExtractionError(
            error instanceof Error
              ? error.message
              : 'Không thể tải thông tin trích xuất.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsExtractionLoading(false)
        }
      }
    }

    void loadExtraction()

    return () => {
      isCancelled = true
    }
  }, [token, cvId, reloadKey])

  // Mỗi khi CV thay đổi thì lấy lại nhóm ngành đã dự đoán.
  useEffect(() => {
    let isCancelled = false

    async function loadClassification() {
      if (!token || !cvId) {
        return
      }

      setIsClassificationLoading(true)
      setClassificationError('')

      try {
        const data = await apiFetch<CVClassification>(
          '/candidate/cv/classification',
          { token },
        )

        if (!isCancelled) {
          setClassification(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        setClassification(null)

        // 404 nghĩa là CV chưa được phân loại, không phải lỗi.
        if (!(error instanceof ApiError && error.status === 404)) {
          setClassificationError(
            error instanceof Error
              ? error.message
              : 'Không thể tải nhóm ngành của CV.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsClassificationLoading(false)
        }
      }
    }

    void loadClassification()

    return () => {
      isCancelled = true
    }
  }, [token, cvId, reloadKey])

  // Mỗi khi CV thay đổi thì lấy lại danh sách việc làm gợi ý.
  useEffect(() => {
    let isCancelled = false

    async function loadRecommendations() {
      if (!token || !cvId) {
        setRecommendations([])
        return
      }

      setIsRecommendationLoading(true)
      setRecommendationError('')

      try {
        const data = await apiFetch<JobRecommendationList>(
          buildRecommendationPath(recommendationPage),
          { token },
        )

        // Trang đang xem vượt quá số trang (ví dụ vài tin vừa tạm dừng) thì
        // chuyển về trang cuối còn tin.
        if (
          !isCancelled &&
          data.items.length === 0 &&
          data.total > 0 &&
          recommendationPage > data.total_pages
        ) {
          setRecommendationPageState({ cvKey, page: data.total_pages })
          return
        }

        if (!isCancelled) {
          setRecommendations(data.items)
          setIndustryFilter(data.industry_filter)
          setRecommendationPaging({
            total: data.total,
            pageSize: data.page_size,
            totalPages: data.total_pages,
          })
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        setRecommendations([])
        setIndustryFilter(null)
        setRecommendationError(
          error instanceof Error
            ? error.message
            : 'Không thể tải danh sách việc làm phù hợp.',
        )
      } finally {
        if (!isCancelled) {
          setIsRecommendationLoading(false)
        }
      }
    }

    void loadRecommendations()

    return () => {
      isCancelled = true
    }
  }, [token, cvId, reloadKey, recommendationPage, cvKey])

  // Lưu danh sách và thông tin phân trang nhận từ backend.
  function applyRecommendationList(data: JobRecommendationList) {
    setRecommendations(data.items)
    setIndustryFilter(data.industry_filter)
    setRecommendationPaging({
      total: data.total,
      pageSize: data.page_size,
      totalPages: data.total_pages,
    })
  }

  // Chấm lại toàn bộ tin đang tuyển với CV hiện tại.
  async function handleRefreshRecommendations() {
    if (!token || isRefreshingRecommendations) {
      return
    }

    setIsRefreshingRecommendations(true)
    setRecommendationError('')

    try {
      // Chấm lại xong thì xem lại từ trang đầu, nơi có các tin điểm cao nhất.
      const data = await apiFetch<JobRecommendationList>(
        buildRecommendationPath(1),
        { method: 'POST', token },
      )

      applyRecommendationList(data)
      setRecommendationPage(1)
    } catch (error) {
      setRecommendationError(
        error instanceof Error
          ? error.message
          : 'Không thể làm mới danh sách việc làm phù hợp.',
      )
    } finally {
      setIsRefreshingRecommendations(false)
    }
  }

  // Yêu cầu backend phân loại lại nhóm ngành cho CV hiện tại.
  async function handleReclassify() {
    if (!token || isReclassifying) {
      return
    }

    setIsReclassifying(true)
    setClassificationError('')

    try {
      const data = await apiFetch<CVClassification>(
        '/candidate/cv/classification',
        { method: 'POST', token },
      )

      setClassification(data)
    } catch (error) {
      setClassificationError(
        error instanceof Error
          ? error.message
          : 'Không thể phân loại nhóm ngành.',
      )
    } finally {
      setIsReclassifying(false)
    }
  }

  // Yêu cầu backend trích xuất lại cho CV hiện tại.
  async function handleRerunExtraction() {
    if (!token || isRerunning) {
      return
    }

    setIsRerunning(true)
    setExtractionError('')

    try {
      const data = await apiFetch<CVExtraction>('/candidate/cv/extraction', {
        method: 'POST',
        token,
      })

      setExtraction(data)
    } catch (error) {
      setExtractionError(
        error instanceof Error
          ? error.message
          : 'Không thể trích xuất lại thông tin.',
      )
    } finally {
      setIsRerunning(false)
    }
  }

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null

    setSuccessMessage('')
    setErrorMessage('')

    if (!file) {
      setSelectedFile(null)
      setFileError('')

      return
    }

    const validationError = getCVFileError(file)

    setFileError(validationError)
    setSelectedFile(validationError ? null : file)
  }

  function resetFileInput() {
    setSelectedFile(null)

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!token || !selectedFile || isUploading) {
      return
    }

    setIsUploading(true)
    setErrorMessage('')
    setSuccessMessage('')

    try {
      const uploaded = await apiUpload<CandidateCV>(
        '/candidate/cv',
        selectedFile,
        { token },
      )

      // Bản ghi vừa tải lên chưa kèm nội dung văn bản nên phải lấy lại.
      const detail = await apiFetch<CandidateCV>('/candidate/cv', { token })

      setCV(detail ?? uploaded)

      // Buộc tải lại kết quả trích xuất và danh sách việc làm gợi ý của
      // CV vừa tải lên, thay vì giữ lại số liệu của CV cũ.
      setReloadKey((previous) => previous + 1)
      setSuccessMessage(
        'Đã tải CV lên thành công. Gợi ý việc làm đã được chấm lại theo CV mới.',
      )
      resetFileInput()
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setNeedsProfile(true)
      } else {
        setErrorMessage(
          error instanceof Error ? error.message : 'Không thể tải CV lên.',
        )
      }
    } finally {
      setIsUploading(false)
    }
  }

  async function handleDownload() {
    if (!token || !cv) {
      return
    }

    setErrorMessage('')

    try {
      const blob = await apiDownload('/candidate/cv/file', { token })
      const objectUrl = URL.createObjectURL(blob)

      const link = document.createElement('a')
      link.href = objectUrl
      link.download = cv.original_filename
      link.click()

      URL.revokeObjectURL(objectUrl)
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Không thể tải file CV.',
      )
    }
  }

  async function handleDelete() {
    const confirmed = window.confirm('Bạn có chắc muốn xóa CV này?')

    if (!confirmed || !token) {
      return
    }

    setIsDeleting(true)
    setErrorMessage('')
    setSuccessMessage('')

    try {
      await apiFetch('/candidate/cv', { method: 'DELETE', token })

      setCV(null)
      setExtraction(null)
      setExtractionError('')
      setClassification(null)
      setClassificationError('')
      setRecommendations([])
      setIndustryFilter(null)
      setRecommendationError('')
      setSuccessMessage('Đã xóa CV.')
      resetFileInput()
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Không thể xóa CV.',
      )
    } finally {
      setIsDeleting(false)
    }
  }

  const statusDisplay = cv ? getCVStatusDisplay(cv.processing_status) : null

  return (
    <section className="space-y-6">
      <div className="rounded-2xl bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">CV của tôi</h1>
        <p className="mt-1 text-sm text-slate-600">
          Tải lên CV dạng PDF, tối đa {CV_MAX_SIZE_MB} MB. Mỗi tài khoản giữ
          một CV, tải lên file mới sẽ thay thế file cũ.
        </p>

        {needsProfile ? (
          <div className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-800">
            <p>Bạn cần tạo hồ sơ ứng viên trước khi tải CV lên.</p>
            <Link
              to="/profile"
              className="mt-2 inline-block font-semibold text-amber-900 hover:underline"
            >
              Tạo hồ sơ ngay
            </Link>
          </div>
        ) : (
          <form onSubmit={handleUpload} className="mt-5 space-y-3">
            <div>
              <label
                htmlFor="cv-file"
                className="block text-sm font-medium text-slate-700"
              >
                Chọn file PDF
              </label>
              <input
                id="cv-file"
                ref={fileInputRef}
                type="file"
                accept={CV_ACCEPT}
                onChange={handleFileChange}
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-700 file:mr-3 file:rounded-md file:border-0 file:bg-slate-100 file:px-3 file:py-1.5 file:text-sm file:font-semibold file:text-slate-700"
              />
              <FieldError message={fileError} />

              {selectedFile && (
                <p className="mt-1 text-sm text-slate-600">
                  {selectedFile.name} · {formatFileSize(selectedFile.size)}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={!selectedFile || isUploading}
              className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isUploading ? 'Đang tải lên...' : 'Tải CV lên'}
            </button>
          </form>
        )}

        {successMessage && (
          <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
            {successMessage}
          </p>
        )}

        {errorMessage && (
          <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {errorMessage}
          </p>
        )}
      </div>

      <div className="rounded-2xl bg-white p-6 shadow-lg">
        <h2 className="text-lg font-semibold text-slate-900">
          CV đang lưu trên hệ thống
        </h2>

        {isLoading ? (
          <p className="mt-4 text-slate-600">Đang tải...</p>
        ) : !cv ? (
          <p className="mt-4 text-slate-600">
            Bạn chưa tải CV nào lên hệ thống.
          </p>
        ) : (
          <div className="mt-4 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="font-semibold break-all text-slate-900">
                  {cv.original_filename}
                </p>
                <p className="mt-1 text-sm text-slate-600">
                  Tải lên lúc {formatDateTime(cv.uploaded_at)}
                </p>
              </div>

              {statusDisplay && (
                <span
                  className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${statusDisplay.badgeClassName}`}
                >
                  {statusDisplay.label}
                </span>
              )}
            </div>

            {statusDisplay?.note && (
              <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
                {statusDisplay.note}
              </p>
            )}

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleDownload}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
              >
                Tải file PDF về
              </button>

              <button
                type="button"
                onClick={handleDelete}
                disabled={isDeleting}
                className="rounded-lg border border-red-300 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isDeleting ? 'Đang xóa...' : 'Xóa CV'}
              </button>
            </div>

            {cv.extracted_text && (
              <div>
                <h3 className="text-sm font-semibold text-slate-700">
                  Nội dung đọc được từ CV
                </h3>
                <pre className="mt-2 max-h-96 overflow-auto rounded-lg bg-slate-50 p-4 text-sm whitespace-pre-wrap text-slate-700">
                  {cv.extracted_text}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>

      {cv && (
        <CVExtractionCard
          extraction={extraction}
          isLoading={isExtractionLoading}
          isRerunning={isRerunning}
          errorMessage={extractionError}
          hasText={Boolean(cv.extracted_text)}
          onRerun={handleRerunExtraction}
        />
      )}

      {cv && (
        <CVClassificationCard
          classification={classification}
          isLoading={isClassificationLoading}
          isRerunning={isReclassifying}
          errorMessage={classificationError}
          hasText={Boolean(cv.extracted_text)}
          onRerun={handleReclassify}
        />
      )}

      {cv && (
        <JobRecommendationCard
          recommendations={recommendations}
          industryFilter={industryFilter}
          isLoading={isRecommendationLoading}
          isRefreshing={isRefreshingRecommendations}
          errorMessage={recommendationError}
          onRefresh={handleRefreshRecommendations}
          page={recommendationPage}
          pageSize={recommendationPaging.pageSize}
          total={recommendationPaging.total}
          totalPages={recommendationPaging.totalPages}
          onPageChange={setRecommendationPage}
        />
      )}
    </section>
  )
}

export default CandidateCVPage
