import { useEffect, useState, type FormEvent } from 'react'

type ProfileWorkspaceProps = {
  token: string
  role: string
}

type ProfileResponse = {
  full_name?: string
  phone?: string | null
  company_name?: string
  website?: string | null
  location: string | null
  bio?: string | null
  description?: string | null
}

const API_URL = import.meta.env.VITE_API_URL

async function readErrorMessage(response: Response) {
  const data = (await response.json().catch(() => null)) as {
    detail?: string
  } | null

  return data?.detail ?? 'Đã xảy ra lỗi. Vui lòng thử lại.'
}

function ProfileWorkspace({ token, role }: ProfileWorkspaceProps) {
  const isCandidate = role === 'candidate'
  const isEmployer = role === 'employer'
  const profileEndpoint = isCandidate
    ? '/candidate/profile'
    : '/employer/profile'

  const [primaryName, setPrimaryName] = useState('')
  const [contactValue, setContactValue] = useState('')
  const [location, setLocation] = useState('')
  const [details, setDetails] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (!isCandidate && !isEmployer) {
      return
    }

    let isCancelled = false

    fetch(`${API_URL}${profileEndpoint}`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })
      .then(async (response) => {
        if (response.status === 404) {
          return null
        }

        if (!response.ok) {
          throw new Error(await readErrorMessage(response))
        }

        return response.json() as Promise<ProfileResponse>
      })
      .then((profile) => {
        if (isCancelled || !profile) {
          return
        }

        setPrimaryName(
          isCandidate
            ? (profile.full_name ?? '')
            : (profile.company_name ?? ''),
        )
        setContactValue(
          isCandidate
            ? (profile.phone ?? '')
            : (profile.website ?? ''),
        )
        setLocation(profile.location ?? '')
        setDetails(
          isCandidate
            ? (profile.bio ?? '')
            : (profile.description ?? ''),
        )
      })
      .catch((error) => {
        if (!isCancelled) {
          setMessage(
            error instanceof Error
              ? error.message
              : 'Không thể tải hồ sơ.',
          )
        }
      })
      .finally(() => {
        if (!isCancelled) {
          setIsLoading(false)
        }
      })

    return () => {
      isCancelled = true
    }
  }, [isCandidate, isEmployer, profileEndpoint, token])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsSaving(true)
    setMessage('')

    const requestBody = isCandidate
      ? {
          full_name: primaryName,
          phone: contactValue || null,
          location: location || null,
          bio: details || null,
        }
      : {
          company_name: primaryName,
          website: contactValue || null,
          location: location || null,
          description: details || null,
        }

    try {
      const response = await fetch(`${API_URL}${profileEndpoint}`, {
        method: 'PUT',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      })

      if (!response.ok) {
        throw new Error(await readErrorMessage(response))
      }

      setMessage('Đã lưu hồ sơ thành công.')
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Không thể lưu hồ sơ.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  if (!isCandidate && !isEmployer) {
    return null
  }

  return (
    <div className="mt-6 border-t border-slate-200 pt-6">
      <h3 className="text-lg font-semibold text-slate-900">
        {isCandidate ? 'Hồ sơ ứng viên' : 'Hồ sơ doanh nghiệp'}
      </h3>

      {isLoading ? (
        <p className="mt-3 text-sm text-slate-600">Đang tải hồ sơ...</p>
      ) : (
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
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
              required
              maxLength={isCandidate ? 150 : 200}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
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
              className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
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
              className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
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
              rows={4}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          {message && (
            <p className="rounded-lg bg-slate-100 p-3 text-sm text-slate-700">
              {message}
            </p>
          )}

          <button
            type="submit"
            disabled={isSaving}
            className="w-full rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:opacity-60"
          >
            {isSaving ? 'Đang lưu...' : 'Lưu hồ sơ'}
          </button>
        </form>
      )}
    </div>
  )
}

export default ProfileWorkspace