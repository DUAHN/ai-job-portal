import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

import SkillTagList from './SkillTagList'
import {
  formatScore,
  getScoreDisplay,
  getScoreWidth,
} from '../lib/matchScore'
import type { JobMatch } from '../types'

type Props = {
  match: JobMatch | null
  isLoading: boolean
  isRerunning: boolean
  errorMessage: string
  // Ứng viên chưa tải CV nào lên nên chưa chấm điểm được.
  needsCV: boolean
  // Ứng viên chưa tạo hồ sơ nên chưa dùng được phần CV.
  needsProfile: boolean
  onRerun: () => void
  // Khối lời giải thích bằng AI, hiện ngay dưới điểm số.
  explanationSlot?: ReactNode
}

// Hiển thị mức độ phù hợp giữa CV của ứng viên và tin tuyển dụng đang xem.
function JobMatchCard({
  match,
  isLoading,
  isRerunning,
  errorMessage,
  needsCV,
  needsProfile,
  onRerun,
  explanationSlot,
}: Props) {
  const display = match ? getScoreDisplay(match.overall_score) : null

  return (
    <div className="mt-6 rounded-xl border border-slate-200 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Mức độ phù hợp với CV của bạn
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Điểm được tính từ nội dung CV và các kỹ năng tin này yêu cầu.
          </p>
        </div>

        {match && (
          <button
            type="button"
            onClick={onRerun}
            disabled={isRerunning}
            className="shrink-0 rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isRerunning ? 'Đang chấm lại...' : 'Chấm lại'}
          </button>
        )}
      </div>

      {errorMessage && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {errorMessage}
        </p>
      )}

      {needsProfile ? (
        <div className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          <p>Bạn cần tạo hồ sơ ứng viên trước khi xem mức độ phù hợp.</p>
          <Link
            to="/profile"
            className="mt-2 inline-block font-semibold text-amber-900 hover:underline"
          >
            Tạo hồ sơ ngay
          </Link>
        </div>
      ) : needsCV ? (
        <div className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          <p>Tải CV lên để xem tin này có phù hợp với bạn không.</p>
          <Link
            to="/candidate/cv"
            className="mt-2 inline-block font-semibold text-amber-900 hover:underline"
          >
            Tải CV lên
          </Link>
        </div>
      ) : isLoading ? (
        <p className="mt-4 text-sm text-slate-600">Đang chấm điểm...</p>
      ) : !match || !display ? null : (
        <div className="mt-5 space-y-5">
          <div>
            <div className="flex items-end justify-between gap-3">
              <p className="text-3xl font-bold text-slate-900">
                {formatScore(match.overall_score)}
                <span className="ml-1 text-base font-medium text-slate-500">
                  / 100
                </span>
              </p>
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${display.badgeClassName}`}
              >
                {display.label}
              </span>
            </div>

            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className={`h-full rounded-full ${display.barClassName}`}
                style={{ width: getScoreWidth(match.overall_score) }}
              />
            </div>
          </div>

          {explanationSlot}

          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-slate-600">Mức giống nội dung tin</dt>
              <dd className="mt-1 text-lg font-semibold text-slate-900">
                {formatScore(match.semantic_score)}
              </dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-slate-600">Mức khớp kỹ năng</dt>
              <dd className="mt-1 text-lg font-semibold text-slate-900">
                {formatScore(match.skill_score)}
              </dd>
            </div>
          </dl>

          <SkillTagList
            title="Kỹ năng bạn đã có"
            skills={match.matched_skills}
            variant="matched"
          />

          <SkillTagList
            title="Kỹ năng còn thiếu"
            skills={match.missing_skills}
            variant="missing"
          />

          {match.matched_skills.length === 0 &&
            match.missing_skills.length === 0 && (
              <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
                Tin này không nêu kỹ năng cụ thể nào, nên điểm chỉ dựa trên
                mức giống nội dung.
              </p>
            )}

          <p className="text-xs text-slate-500">
            Cách tính: {match.model_name ?? 'không rõ'} · Chấm lúc{' '}
            {new Date(match.created_at).toLocaleString('vi-VN')}
          </p>
        </div>
      )}
    </div>
  )
}

export default JobMatchCard
