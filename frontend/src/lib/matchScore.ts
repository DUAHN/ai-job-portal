// Cách hiển thị điểm phù hợp giữa CV và tin tuyển dụng.

export type ScoreDisplay = {
  label: string
  badgeClassName: string
  barClassName: string
}

// Làm tròn điểm để hiển thị, backend trả về số lẻ một chữ số.
export function formatScore(score: number): string {
  return String(Math.round(score))
}

// Ngưỡng của từng mức, phải trùng với SCORE_LEVELS trong
// backend/app/match_explanation.py. Chọn theo bảng "Ngưỡng tương đương" trong
// docs/semantic-scoring-comparison.md.
export const SCORE_THRESHOLDS = {
  high: 80,
  good: 60,
  partial: 40,
} as const

// Chia điểm thành bốn mức để ứng viên đọc nhanh, kèm màu tương ứng.
export function getScoreDisplay(score: number): ScoreDisplay {
  if (score >= SCORE_THRESHOLDS.high) {
    return {
      label: 'Rất phù hợp',
      badgeClassName: 'bg-green-100 text-green-800',
      barClassName: 'bg-green-600',
    }
  }

  if (score >= SCORE_THRESHOLDS.good) {
    return {
      label: 'Phù hợp',
      badgeClassName: 'bg-blue-100 text-blue-800',
      barClassName: 'bg-blue-600',
    }
  }

  if (score >= SCORE_THRESHOLDS.partial) {
    return {
      label: 'Phù hợp một phần',
      badgeClassName: 'bg-amber-100 text-amber-800',
      barClassName: 'bg-amber-500',
    }
  }

  return {
    label: 'Ít phù hợp',
    badgeClassName: 'bg-slate-200 text-slate-700',
    barClassName: 'bg-slate-400',
  }
}

// Giới hạn bề rộng thanh điểm trong khoảng 0 đến 100 phần trăm.
export function getScoreWidth(score: number): string {
  return `${Math.min(100, Math.max(0, score))}%`
}
