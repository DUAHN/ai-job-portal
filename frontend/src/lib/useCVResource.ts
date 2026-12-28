import { useEffect, useState } from 'react'

import { ApiError, apiFetch, getErrorMessage } from './api'

type Options = {
  path: string
  token: string | null
  cvId: number | null
  // Đổi khóa này để buộc tải lại, kể cả khi id của CV không đổi.
  reloadKey: number
  loadErrorMessage: string
  rerunErrorMessage: string
}

// Một kết quả phân tích gắn với CV hiện tại (trích xuất, phân loại ngành):
// GET để xem bản đã lưu, POST để chạy lại.
export function useCVResource<T>({
  path,
  token,
  cvId,
  reloadKey,
  loadErrorMessage,
  rerunErrorMessage,
}: Options) {
  const [data, setData] = useState<T | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isRerunning, setIsRerunning] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  // Mỗi khi CV thay đổi thì lấy lại kết quả tương ứng.
  useEffect(() => {
    let isCancelled = false

    async function load() {
      if (!token || !cvId) {
        return
      }

      setIsLoading(true)
      setErrorMessage('')

      try {
        const loaded = await apiFetch<T>(path, { token })

        if (!isCancelled) {
          setData(loaded)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        setData(null)

        // 404 nghĩa là CV chưa có kết quả này, không phải lỗi.
        if (!(error instanceof ApiError && error.status === 404)) {
          setErrorMessage(getErrorMessage(error, loadErrorMessage))
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false)
        }
      }
    }

    void load()

    return () => {
      isCancelled = true
    }
  }, [path, token, cvId, reloadKey, loadErrorMessage])

  // Yêu cầu backend chạy lại cho CV hiện tại.
  async function rerun() {
    if (!token || isRerunning) {
      return
    }

    setIsRerunning(true)
    setErrorMessage('')

    try {
      setData(await apiFetch<T>(path, { method: 'POST', token }))
    } catch (error) {
      setErrorMessage(getErrorMessage(error, rerunErrorMessage))
    } finally {
      setIsRerunning(false)
    }
  }

  // Bỏ kết quả đang giữ, dùng khi CV bị xóa.
  function reset() {
    setData(null)
    setErrorMessage('')
  }

  return { data, isLoading, isRerunning, errorMessage, rerun, reset }
}
