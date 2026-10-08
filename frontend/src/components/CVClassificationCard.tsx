import type { CVClassification } from '../types'

// Đổi xác suất 0–1 thành phần trăm làm tròn.
function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`
}

type Props = {
  classification: CVClassification | null
  isLoading: boolean
  isRerunning: boolean
  errorMessage: string
  // CV dạng ảnh thì không có chữ để phân loại.
  hasText: boolean
  onRerun: () => void
}

// Hiển thị nhóm ngành mô hình dự đoán cho CV, kèm các ngành gần nhất.
function CVClassificationCard({
  classification,
  isLoading,
  isRerunning,
  errorMessage,
  hasText,
  onRerun,
}: Props) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow-lg">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Nhóm ngành của CV
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Mô hình học máy đọc CV và đoán ngành nghề phù hợp nhất.
          </p>
        </div>

        <button
          type="button"
          onClick={onRerun}
          disabled={isRerunning || isLoading || !hasText}
          className="shrink-0 rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isRerunning ? 'Đang phân loại...' : 'Phân loại lại'}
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
          CV này chưa đọc được chữ nên chưa thể phân loại nhóm ngành.
        </p>
      ) : !classification ? (
        <p className="mt-4 text-slate-600">
          CV này chưa được phân loại. Bấm "Phân loại lại" để chạy.
        </p>
      ) : (
        <div className="mt-5 space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            {classification.is_confident ? (
              <span className="rounded-full bg-indigo-100 px-4 py-1.5 text-sm font-semibold text-indigo-800">
                {classification.label_name}
              </span>
            ) : (
              <span className="rounded-full bg-amber-100 px-4 py-1.5 text-sm font-semibold text-amber-800">
                Chưa xác định rõ ngành
              </span>
            )}
            <span className="text-sm text-slate-600">
              Độ tin cậy {formatPercent(classification.confidence)}
            </span>
          </div>

          {!classification.is_confident && (
            <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
              Mô hình chưa đủ chắc chắn (độ tin cậy dưới{' '}
              {formatPercent(classification.min_confidence)}) để kết luận ngành
              của CV này. Hệ thống lấy thêm các ngành gần nhất cho tới khi đủ độ
              chắc chắn để ưu tiên tin theo nhóm ngành; nếu vẫn chưa đủ thì danh
              sách gợi ý gồm tin của mọi ngành, xếp theo điểm phù hợp (xem dòng
              giải thích phía trên danh sách gợi ý). Nguyên nhân thường gặp là CV
              ngắn, trộn nhiều lĩnh vực, hoặc thuộc ngành mô hình chưa được học.
            </p>
          )}

          {!classification.is_confident && (
            <p className="text-sm font-medium text-slate-600">
              Các ngành gần nhất (chỉ để tham khảo)
            </p>
          )}

          <ul className="space-y-2">
            {classification.top_labels.map((item) => (
              <li key={item.label}>
                <div
                  className={`flex justify-between text-sm ${
                    classification.is_confident ? 'text-slate-700' : 'text-slate-500'
                  }`}
                >
                  <span>{item.label_name}</span>
                  <span>{formatPercent(item.confidence)}</span>
                </div>
                <div className="mt-1 h-2 rounded-full bg-slate-100">
                  <div
                    className={`h-2 rounded-full ${
                      classification.is_confident ? 'bg-indigo-500' : 'bg-slate-400'
                    }`}
                    style={{ width: formatPercent(item.confidence) }}
                  />
                </div>
              </li>
            ))}
          </ul>

          <p className="text-xs text-slate-500">
            Mô hình: {classification.model_name ?? 'không rõ'} · Phân loại lúc{' '}
            {new Date(classification.classified_at).toLocaleString('vi-VN')}
          </p>
        </div>
      )}
    </div>
  )
}

export default CVClassificationCard
