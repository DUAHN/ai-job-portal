import { useEffect, useState } from 'react'

import { roleLabels } from '../auth/AuthContext'
import { useAuth } from '../auth/useAuth'
import { apiFetch } from '../lib/api'
import type { AdminJob, AdminOverview, AdminUser } from '../types'

type AdminTab = 'users' | 'jobs'

const tabs: { key: AdminTab; label: string }[] = [
  { key: 'users', label: 'Tài khoản' },
  { key: 'jobs', label: 'Tin tuyển dụng' },
]

// Một ô số liệu trong phần tổng quan.
function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-slate-200 p-4">
      <p className="text-sm text-slate-600">{label}</p>
      <p className="mt-1 text-2xl font-bold text-slate-900">{value}</p>
    </div>
  )
}

// Trang quản trị: xem số liệu, khóa tài khoản và ẩn tin tuyển dụng.
function AdminPage() {
  const { currentUser, token } = useAuth()

  const [activeTab, setActiveTab] = useState<AdminTab>('users')
  const [overview, setOverview] = useState<AdminOverview | null>(null)
  const [users, setUsers] = useState<AdminUser[]>([])
  const [jobs, setJobs] = useState<AdminJob[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')
  const [updatingKey, setUpdatingKey] = useState<string | null>(null)

  useEffect(() => {
    let isCancelled = false

    async function loadAdminData() {
      if (!token) {
        return
      }

      setIsLoading(true)
      setErrorMessage('')

      try {
        const [overviewData, usersData, jobsData] = await Promise.all([
          apiFetch<AdminOverview>('/admin/overview', { token }),
          apiFetch<AdminUser[]>('/admin/users', { token }),
          apiFetch<AdminJob[]>('/admin/jobs', { token }),
        ])

        if (!isCancelled) {
          setOverview(overviewData)
          setUsers(usersData)
          setJobs(jobsData)
        }
      } catch (error) {
        if (!isCancelled) {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải dữ liệu quản trị.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadAdminData()

    return () => {
      isCancelled = true
    }
  }, [token])

  async function toggleUserStatus(user: AdminUser) {
    setUpdatingKey(`user-${user.id}`)
    setErrorMessage('')

    try {
      const updated = await apiFetch<AdminUser>(
        `/admin/users/${user.id}/status`,
        {
          method: 'PUT',
          body: { is_active: !user.is_active },
          token,
        },
      )

      setUsers((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      )

      setOverview((current) =>
        current
          ? {
              ...current,
              locked_user_count:
                current.locked_user_count + (updated.is_active ? -1 : 1),
            }
          : current,
      )
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể thay đổi trạng thái tài khoản.',
      )
    } finally {
      setUpdatingKey(null)
    }
  }

  async function toggleJobStatus(job: AdminJob) {
    setUpdatingKey(`job-${job.id}`)
    setErrorMessage('')

    try {
      const updated = await apiFetch<AdminJob>(
        `/admin/jobs/${job.id}/status`,
        {
          method: 'PUT',
          body: { is_active: !job.is_active },
          token,
        },
      )

      setJobs((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      )

      setOverview((current) =>
        current
          ? {
              ...current,
              active_job_count:
                current.active_job_count + (updated.is_active ? 1 : -1),
              paused_job_count:
                current.paused_job_count + (updated.is_active ? -1 : 1),
            }
          : current,
      )
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Không thể thay đổi trạng thái tin tuyển dụng.',
      )
    } finally {
      setUpdatingKey(null)
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">Quản trị hệ thống</h1>

        {isLoading ? (
          <p className="mt-4 text-slate-600">Đang tải dữ liệu...</p>
        ) : overview ? (
          <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Ứng viên" value={overview.candidate_count} />
            <StatCard
              label="Nhà tuyển dụng"
              value={overview.employer_count}
            />
            <StatCard
              label="Tài khoản bị khóa"
              value={overview.locked_user_count}
            />
            <StatCard
              label="Lượt ứng tuyển"
              value={overview.application_count}
            />
            <StatCard
              label="Tin đang tuyển"
              value={overview.active_job_count}
            />
            <StatCard
              label="Tin đã tạm dừng"
              value={overview.paused_job_count}
            />
            <StatCard label="Quản trị viên" value={overview.admin_count} />
          </div>
        ) : null}

        {errorMessage && (
          <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {errorMessage}
          </p>
        )}
      </section>

      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <div className="mb-5 inline-flex rounded-lg bg-slate-100 p-1">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`rounded-md px-4 py-2 text-sm font-medium ${
                activeTab === tab.key
                  ? 'bg-white text-blue-700 shadow'
                  : 'text-slate-600'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {isLoading ? (
          <p className="text-slate-600">Đang tải...</p>
        ) : activeTab === 'users' ? (
          users.length === 0 ? (
            <p className="text-slate-600">Chưa có tài khoản nào.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-3xl text-left text-sm">
                <thead className="border-b border-slate-200 text-slate-600">
                  <tr>
                    <th className="pb-3 pr-4 font-medium">Email</th>
                    <th className="pb-3 pr-4 font-medium">Vai trò</th>
                    <th className="pb-3 pr-4 font-medium">Trạng thái</th>
                    <th className="pb-3 font-medium">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => (
                    <tr
                      key={user.id}
                      className="border-b border-slate-100 last:border-0"
                    >
                      <td className="py-3 pr-4 text-slate-900">
                        {user.email}
                        {user.id === currentUser?.id && (
                          <span className="ml-2 text-xs text-slate-500">
                            (bạn)
                          </span>
                        )}
                      </td>
                      <td className="py-3 pr-4 text-slate-600">
                        {roleLabels[user.role] ?? user.role}
                      </td>
                      <td className="py-3 pr-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            user.is_active
                              ? 'bg-emerald-50 text-emerald-700'
                              : 'bg-red-50 text-red-700'
                          }`}
                        >
                          {user.is_active ? 'Đang hoạt động' : 'Đã khóa'}
                        </span>
                      </td>
                      <td className="py-3">
                        {user.id === currentUser?.id ? (
                          <span className="text-xs text-slate-500">
                            Không thể tự khóa
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => toggleUserStatus(user)}
                            disabled={updatingKey === `user-${user.id}`}
                            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
                          >
                            {user.is_active ? 'Khóa tài khoản' : 'Mở khóa'}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : jobs.length === 0 ? (
          <p className="text-slate-600">Chưa có tin tuyển dụng nào.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-3xl text-left text-sm">
              <thead className="border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="pb-3 pr-4 font-medium">Tiêu đề</th>
                  <th className="pb-3 pr-4 font-medium">Doanh nghiệp</th>
                  <th className="pb-3 pr-4 font-medium">Ứng viên</th>
                  <th className="pb-3 pr-4 font-medium">Trạng thái</th>
                  <th className="pb-3 font-medium">Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job) => (
                  <tr
                    key={job.id}
                    className="border-b border-slate-100 last:border-0"
                  >
                    <td className="py-3 pr-4 text-slate-900">{job.title}</td>
                    <td className="py-3 pr-4 text-slate-600">
                      {job.company_name}
                    </td>
                    <td className="py-3 pr-4 text-slate-600">
                      {job.application_count}
                    </td>
                    <td className="py-3 pr-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          job.is_active
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {job.is_active ? 'Đang tuyển' : 'Đã tạm dừng'}
                      </span>
                    </td>
                    <td className="py-3">
                      <button
                        type="button"
                        onClick={() => toggleJobStatus(job)}
                        disabled={updatingKey === `job-${job.id}`}
                        className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        {job.is_active ? 'Ẩn tin' : 'Hiện lại'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

export default AdminPage
