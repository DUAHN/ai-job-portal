import { Link } from 'react-router-dom'

import {
  formatScore,
  getScoreDisplay,
  getScoreWidth,
} from '../lib/matchScore'
import type { JobRecommendation } from '../types'

// Số kỹ năng hiển thị tối đa cho mỗi việc làm gợi ý, tránh thẻ quá dài.
const MAX_VISIBLE_SKILLS = 6

type Props = {
  recommendations: JobRecommendation[]
  isLoading: boolean
  isRefreshing: boolean
  errorMessage: string
  onRefresh: () => void
}

// Danh sách kỹ năng rút gọn, phần dư hiển thị dạng "+n".
function SkillLine({
  title,
  skills,
  className,
}: {
  title: string
  skills: string[]
  className: string
}) {
  if (skills.length === 0) {
    return null
  }

  const visible = skills.slice(0, MAX_VISIBLE_SKILLS)
  const remaining = skills.length - visible.length

  return (
    <div className="mt-3">
      <p className="text-xs font-semibold text-slate-600">{title}</p>
      <ul className="mt-1 flex flex-wrap gap-1.5">
        {visible.map((skill) => (
          <li
            key={skill}
            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${className}`}
          >
            {skill}
          </li>
        ))}
        {remaining > 0 && (
          <li className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-600">
            +{remaining}
          </li>
        )}
      </ul>
    </div>
  )
}

// Khối "Việc làm phù hợp với CV của bạn" trên trang CV của ứng viên.
function JobRecommendationCard({
  recommendations,
  isLoading,
  isRefreshing,
  errorMessage,
  onRefresh,
}: Props) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow-lg">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Việc làm phù hợp với CV của bạn
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Hệ thống so CV của bạn với các tin đang tuyển và xếp theo mức độ
            phù hợp.
          </p>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing || isLoading}
          className="shrink-0 rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isRefreshing ? 'Đang chấm lại...' : 'Làm mới gợi ý'}
        </button>
      </div>

      {errorMessage && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {errorMessage}
        </p>
      )}

      {isLoading ? (
        <p className="mt-4 text-slate-600">Đang tìm việc làm phù hợp...</p>
      ) : recommendations.length === 0 ? (
        <p className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
          Chưa có việc làm nào để gợi ý. Hiện chưa có tin tuyển dụng đang mở,
          bạn thử lại sau nhé.
        </p>
      ) : (
        <ul className="mt-5 space-y-4">
          {recommendations.map((item) => {
            const display = getScoreDisplay(item.overall_score)

            return (
              <li
                key={item.job_id}
                className="rounded-xl border border-slate-200 p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <Link
                      to={`/jobs/${item.job_id}`}
                      className="font-semibold text-slate-900 hover:text-blue-700 hover:underline"
                    >
                      {item.title}
                    </Link>
                    <p className="mt-0.5 text-sm font-medium text-blue-700">
                      {item.company_name}
                    </p>
                    <p className="mt-1 text-xs text-slate-600">
                      {item.location ?? 'Không yêu cầu địa điểm'} ·{' '}
                      {item.employment_type ?? 'Chưa xác định loại hình'}
                    </p>
                  </div>

                  <div className="shrink-0 text-right">
                    <p className="text-2xl font-bold text-slate-900">
                      {formatScore(item.overall_score)}
                    </p>
                    <span
                      className={`mt-1 inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${display.badgeClassName}`}
                    >
                      {display.label}
                    </span>
                  </div>
                </div>

                <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className={`h-full rounded-full ${display.barClassName}`}
                    style={{ width: getScoreWidth(item.overall_score) }}
                  />
                </div>

                <SkillLine
                  title="Kỹ năng bạn đã có"
                  skills={item.matched_skills}
                  className="bg-green-50 text-green-800"
                />

                <SkillLine
                  title="Kỹ năng còn thiếu"
                  skills={item.missing_skills}
                  className="bg-amber-50 text-amber-800"
                />
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

export default JobRecommendationCard
