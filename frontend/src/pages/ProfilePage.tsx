import { useEffect, useState, type FormEvent } from 'react'

import { useAuth } from '../auth/useAuth'
import FieldError from '../components/FieldError'
import { ApiError, apiFetch } from '../lib/api'
import {
  collectErrors,
  fieldClassName,
  validatePhone,
  validateRequired,
  validateWebsite,
  type FieldErrors,
} from '../lib/validation'
import type { CandidateProfile, EmployerProfile } from '../types'

type ProfileResponse = Partial<CandidateProfile> & Partial<EmployerProfile>

// Trang hồ sơ dùng chung cho ứng viên và nhà tuyển dụng.
function ProfilePage() {
  const { currentUser, token } = useAuth()

  const isCandidate = currentUser?.role === 'candidate'
  const isEmployer = currentUser?.role === 'employer'
  const profileEndpoint = isCandidate
    ? '/candidate/profile'
    : '/employer/profile'

  const [primaryName, setPrimaryName] = useState('')
  const [contactValue, setContactValue] = useState('')
  const [location, setLocation] = useState('')
  const [details, setDetails] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})

  useEffect(() => {
    let isCancelled = false

    async function loadProfile() {
      if (!token || (!isCandidate && !isEmployer)) {
        setIsLoading(false)
        return
      }

      setIsLoading(true)

      try {
        const profile = await apiFetch<ProfileResponse>(profileEndpoint, {
          token,
        })

        if (isCancelled) {
          return
        }

        setPrimaryName(
          isCandidate
            ? (profile.full_name ?? '')
            : (profile.company_name ?? ''),
        )
        setContactValue(
          isCandidate ? (profile.phone ?? '') : (profile.website ?? ''),
        )
        setLocation(profile.location ?? '')
        setDetails(
          isCandidate ? (profile.bio ?? '') : (profile.description ?? ''),
        )
      } catch (error) {
        if (isCancelled) {
          return
        }

        // 404 nghĩa là chưa có hồ sơ, để form trống cho người dùng tạo mới.
        if (!(error instanceof ApiError && error.status === 404)) {
          setErrorMessage(
            error instanceof Error ? error.message : 'Không thể tải hồ sơ.',
          )
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadProfile()

    return () => {
      isCancelled = true
    }
  }, [isCandidate, isEmployer, profileEndpoint, token])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage('')
    setSuccessMessage('')

    const errors = collectErrors({
      primaryName: validateRequired(
        primaryName,
        isCandidate ? 'Họ và tên' : 'Tên doanh nghiệp',
      ),
      contactValue: isCandidate
        ? validatePhone(contactValue)
        : validateWebsite(contactValue),
    })

    setFieldErrors(errors)

    if (Object.keys(errors).length > 0) {
      return
    }

    setIsSaving(true)

    const requestBody = isCandidate
      ? {
          full_name: primaryName.trim(),
          phone: contactValue.trim() || null,
          location: location.trim() || null,
          bio: details.trim() || null,
        }
      : {
          company_name: primaryName.trim(),
          website: contactValue.trim() || null,
          location: location.trim() || null,
          description: details.trim() || null,
        }

    try {
      await apiFetch(profileEndpoint, {
        method: 'PUT',
        body: requestBody,
        token,
      })

      setSuccessMessage('Đã lưu hồ sơ thành công.')
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Không thể lưu hồ sơ.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  if (!isCandidate && !isEmployer) {
    return (
      <section className="rounded-2xl bg-white p-6 shadow-lg">
        <h1 className="text-2xl font-bold text-slate-900">Hồ sơ</h1>
        <p className="mt-3 text-slate-600">
          Tài khoản quản trị viên không có hồ sơ ứng viên hoặc doanh nghiệp.
        </p>
      </section>
    )
  }

  return (
    <section className="mx-auto max-w-2xl rounded-2xl bg-white p-6 shadow-lg">
      <h1 className="text-2xl font-bold text-slate-900">
        {isCandidate ? 'Hồ sơ ứng viên' : 'Hồ sơ doanh nghiệp'}
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        {isCandidate
          ? 'Hoàn thiện hồ sơ trước khi ứng tuyển việc làm.'
          : 'Hoàn thiện hồ sơ doanh nghiệp trước khi đăng tin tuyển dụng.'}
      </p>

      {isLoading ? (
        <p className="mt-4 text-sm text-slate-600">Đang tải hồ sơ...</p>
      ) : (
        <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-4">
          <div>
            <label
              htmlFor="profile-name"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              {isCandidate ? 'Họ và tên' : 'Tên doanh nghiệp'}
            </label>
            <input
              id="profile-name"
              value={primaryName}
              onChange={(event) => setPrimaryName(event.target.value)}
              maxLength={isCandidate ? 150 : 200}
              aria-invalid={Boolean(fieldErrors.primaryName)}
              className={fieldClassName(Boolean(fieldErrors.primaryName))}
            />
            <FieldError message={fieldErrors.primaryName} />
          </div>

          <div>
            <label
              htmlFor="profile-contact"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              {isCandidate ? 'Số điện thoại' : 'Website'}
            </label>
            <input
              id="profile-contact"
              type={isCandidate ? 'tel' : 'url'}
              value={contactValue}
              onChange={(event) => setContactValue(event.target.value)}
              maxLength={isCandidate ? 20 : 255}
              placeholder={isCandidate ? '0901234567' : 'https://example.com'}
              aria-invalid={Boolean(fieldErrors.contactValue)}
              className={fieldClassName(Boolean(fieldErrors.contactValue))}
            />
            <FieldError message={fieldErrors.contactValue} />
          </div>

          <div>
            <label
              htmlFor="profile-location"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Địa điểm
            </label>
            <input
              id="profile-location"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              maxLength={150}
              className={fieldClassName(false)}
            />
          </div>

          <div>
            <label
              htmlFor="profile-details"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              {isCandidate ? 'Giới thiệu bản thân' : 'Mô tả doanh nghiệp'}
            </label>
            <textarea
              id="profile-details"
              value={details}
              onChange={(event) => setDetails(event.target.value)}
              maxLength={isCandidate ? 2000 : 3000}
              rows={5}
              className={fieldClassName(false)}
            />
          </div>

          {errorMessage && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {errorMessage}
            </p>
          )}

          {successMessage && (
            <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">
              {successMessage}
            </p>
          )}

          <button
            type="submit"
            disabled={isSaving}
            className="w-full rounded-lg bg-blue-700 px-4 py-2.5 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSaving ? 'Đang lưu...' : 'Lưu hồ sơ'}
          </button>
        </form>
      )}
    </section>
  )
}

export default ProfilePage
