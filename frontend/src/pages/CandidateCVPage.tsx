import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import CVClassificationCard from '../components/CVClassificationCard'
import CVExtractionCard from '../components/CVExtractionCard'
import FieldError from '../components/FieldError'
import JobRecommendationCard from '../components/JobRecommendationCard'
import { useAuth } from '../auth/useAuth'
import {
  ApiError,
  apiDownload,
  apiFetch,
  apiUpload,
  getErrorMessage,
} from '../lib/api'
import {
  CV_ACCEPT,
  CV_MAX_SIZE_MB,
  formatFileSize,
  getCVFileError,
  getCVStatusDisplay,
} from '../lib/cvFile'
import { useCVResource } from '../lib/useCVResource'
import { useRecommendations } from '../lib/useRecommendations'
import type {
  CandidateCV,
  CVClassification,
  CVExtraction,
} from '../types'

// Hiển thị ngày giờ theo định dạng Việt Nam.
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

  const extraction = useCVResource<CVExtraction>({
    path: '/candidate/cv/extraction',
    token,
    cvId,
    reloadKey,
    loadErrorMessage: 'Không thể tải thông tin trích xuất.',
    rerunErrorMessage: 'Không thể trích xuất lại thông tin.',
  })
  const classification = useCVResource<CVClassification>({
    path: '/candidate/cv/classification',
    token,
    cvId,
    reloadKey,
    loadErrorMessage: 'Không thể tải nhóm ngành của CV.',
    rerunErrorMessage: 'Không thể phân loại nhóm ngành.',
  })
  const recommendations = useRecommendations(token, cvId, reloadKey)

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
            getErrorMessage(error, 'Không thể tải thông tin CV.'),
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
          getErrorMessage(error, 'Không thể tải CV lên.'),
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
        getErrorMessage(error, 'Không thể tải file CV.'),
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
      extraction.reset()
      classification.reset()
      recommendations.reset()
      setSuccessMessage('Đã xóa CV.')
      resetFileInput()
    } catch (error) {
      setErrorMessage(
        getErrorMessage(error, 'Không thể xóa CV.'),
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
          extraction={extraction.data}
          isLoading={extraction.isLoading}
          isRerunning={extraction.isRerunning}
          errorMessage={extraction.errorMessage}
          hasText={Boolean(cv.extracted_text)}
          onRerun={extraction.rerun}
        />
      )}

      {cv && (
        <CVClassificationCard
          classification={classification.data}
          isLoading={classification.isLoading}
          isRerunning={classification.isRerunning}
          errorMessage={classification.errorMessage}
          hasText={Boolean(cv.extracted_text)}
          onRerun={classification.rerun}
        />
      )}

      {cv && (
        <JobRecommendationCard
          recommendations={recommendations.recommendations}
          industryFilter={recommendations.industryFilter}
          isLoading={recommendations.isLoading}
          isRefreshing={recommendations.isRefreshing}
          errorMessage={recommendations.errorMessage}
          onRefresh={recommendations.refresh}
          page={recommendations.page}
          pageSize={recommendations.pageSize}
          total={recommendations.total}
          totalPages={recommendations.totalPages}
          onPageChange={recommendations.setPage}
        />
      )}
    </section>
  )
}

export default CandidateCVPage
