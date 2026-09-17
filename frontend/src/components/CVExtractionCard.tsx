import type {
  CVEducationEntry,
  CVExperienceEntry,
  CVExtraction,
} from '../types'

// Ghép các phần của một mục thành dòng tiêu đề, bỏ qua phần bị trống.
function joinParts(parts: string[]): string {
  return parts.filter((part) => part.trim() !== '').join(' · ')
}

type Props = {
  extraction: CVExtraction | null
  isLoading: boolean
  isRerunning: boolean
  errorMessage: string
  // CV dạng ảnh thì không có chữ để trích xuất.
  hasText: boolean
  onRerun: () => void
}

// Hiển thị kết quả trích xuất thông tin có cấu trúc từ CV.
function CVExtractionCard({
  extraction,
  isLoading,
  isRerunning,
  errorMessage,
  hasText,
  onRerun,
}: Props) {
  const isEmpty =
    extraction !== null &&
    extraction.skills.length === 0 &&
    extraction.education.length === 0 &&
    extraction.experience.length === 0 &&
    !extraction.professional_summary

  return (
    <div className="rounded-2xl bg-white p-6 shadow-lg">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Thông tin trích xuất từ CV
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Hệ thống tự đọc CV và tách ra kỹ năng, học vấn, kinh nghiệm.
          </p>
        </div>

        <button
          type="button"
          onClick={onRerun}
          disabled={isRerunning || isLoading}
          className="shrink-0 rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isRerunning ? 'Đang trích xuất...' : 'Trích xuất lại'}
        </button>
      </div>

      {errorMessage && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {errorMessage}
        </p>
      )}

      {isLoading ? (
        <p className="mt-4 text-slate-600">Đang tải...</p>
      ) : !hasText ? (
        <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          CV này chưa đọc được chữ nên chưa có thông tin để trích xuất.
        </p>
      ) : !extraction ? (
        <p className="mt-4 text-slate-600">
          CV này chưa được trích xuất. Bấm "Trích xuất lại" để chạy.
        </p>
      ) : isEmpty ? (
        <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          Chưa tách được thông tin nào từ CV này. CV nên có các mục rõ ràng
          như Học vấn, Kinh nghiệm, Kỹ năng để hệ thống nhận ra.
        </p>
      ) : (
        <div className="mt-5 space-y-6">
          {extraction.professional_summary && (
            <section>
              <h3 className="text-sm font-semibold text-slate-700">
                Tóm tắt
              </h3>
              <p className="mt-2 text-sm text-slate-700">
                {extraction.professional_summary}
              </p>
            </section>
          )}

          {extraction.skills.length > 0 && (
            <section>
              <h3 className="text-sm font-semibold text-slate-700">
                Kỹ năng ({extraction.skills.length})
              </h3>
              <ul className="mt-2 flex flex-wrap gap-2">
                {extraction.skills.map((skill) => (
                  <li
                    key={skill}
                    className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800"
                  >
                    {skill}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {extraction.education.length > 0 && (
            <section>
              <h3 className="text-sm font-semibold text-slate-700">Học vấn</h3>
              <ul className="mt-2 space-y-3">
                {extraction.education.map(
                  (entry: CVEducationEntry, index: number) => (
                    <li
                      key={`${entry.institution}-${index}`}
                      className="rounded-lg bg-slate-50 p-3"
                    >
                      <p className="text-sm font-semibold text-slate-900">
                        {joinParts([entry.institution, entry.degree])}
                      </p>
                      {entry.time_period && (
                        <p className="mt-1 text-xs text-slate-600">
                          {entry.time_period}
                        </p>
                      )}
                      {entry.details && (
                        <p className="mt-1 text-sm text-slate-700">
                          {entry.details}
                        </p>
                      )}
                    </li>
                  ),
                )}
              </ul>
            </section>
          )}

          {extraction.experience.length > 0 && (
            <section>
              <h3 className="text-sm font-semibold text-slate-700">
                Kinh nghiệm
              </h3>
              <ul className="mt-2 space-y-3">
                {extraction.experience.map(
                  (entry: CVExperienceEntry, index: number) => (
                    <li
                      key={`${entry.company}-${index}`}
                      className="rounded-lg bg-slate-50 p-3"
                    >
                      <p className="text-sm font-semibold text-slate-900">
                        {joinParts([entry.position, entry.company])}
                      </p>
                      {entry.time_period && (
                        <p className="mt-1 text-xs text-slate-600">
                          {entry.time_period}
                        </p>
                      )}
                      {entry.details && (
                        <p className="mt-1 text-sm text-slate-700">
                          {entry.details}
                        </p>
                      )}
                    </li>
                  ),
                )}
              </ul>
            </section>
          )}

          <p className="text-xs text-slate-500">
            Phương pháp: {extraction.model_name ?? 'không rõ'} · Trích xuất lúc{' '}
            {new Date(extraction.extracted_at).toLocaleString('vi-VN')}
          </p>
        </div>
      )}
    </div>
  )
}

export default CVExtractionCard
