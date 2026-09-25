import type { JobMatchExplanation } from '../types'

type Props = {
  explanation: JobMatchExplanation | null
  isLoading: boolean
  isRegenerating: boolean
  errorMessage: string
  onRegenerate: () => void
}

// Lời giải thích bằng AI cho điểm phù hợp. Điểm vẫn do hệ thống chấm,
// AI chỉ diễn giải lại bằng lời cho ứng viên dễ hiểu.
function MatchExplanation({
  explanation,
  isLoading,
  isRegenerating,
  errorMessage,
  onRegenerate,
}: Props) {
  const text = explanation?.explanation ?? null
  const notice =
    explanation && explanation.status !== 'ready' ? explanation.message : null
  // Chưa bật AI thì bấm tạo lại cũng không có tác dụng, nên ẩn nút.
  const canRegenerate =
    explanation !== null && explanation.status !== 'unavailable'

  return (
    <div className="rounded-lg border border-indigo-100 bg-indigo-50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-900">
          Vì sao có mức phù hợp này
          <span className="ml-2 rounded-full bg-indigo-100 px-2 py-0.5 text-xs font-semibold text-indigo-700">
            AI
          </span>
        </h3>

        {canRegenerate && !isLoading && (
          <button
            type="button"
            onClick={onRegenerate}
            disabled={isRegenerating}
            className="rounded-lg px-2 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isRegenerating ? 'Đang viết lại...' : 'Tạo lại'}
          </button>
        )}
      </div>

      {isLoading ? (
        <p className="mt-2 text-sm text-slate-600">
          Đang viết lời giải thích...
        </p>
      ) : (
        <>
          {text && (
            <p className="mt-2 text-sm leading-6 text-slate-800">{text}</p>
          )}

          {notice && (
            <p className="mt-2 text-sm text-slate-600">{notice}</p>
          )}

          {errorMessage && (
            <p className="mt-2 text-sm text-red-700">{errorMessage}</p>
          )}

          {text && (
            <p className="mt-3 text-xs text-slate-500">
              Lời giải thích do AI viết dựa trên điểm và kỹ năng ở trên, chỉ
              mang tính tham khảo.
            </p>
          )}
        </>
      )}
    </div>
  )
}

export default MatchExplanation
