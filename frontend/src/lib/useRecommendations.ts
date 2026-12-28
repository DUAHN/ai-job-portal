import { useCallback, useEffect, useState } from 'react'

import type {
  IndustryFilter,
  JobRecommendation,
  JobRecommendationList,
} from '../types'
import { apiFetch, getErrorMessage } from './api'

// Số việc làm gợi ý mỗi trang.
const PAGE_SIZE = 5

// Đường dẫn API gợi ý kèm trang cần xem.
function buildPath(page: number): string {
  return `/candidate/job-recommendations?page=${page}&page_size=${PAGE_SIZE}`
}

// Danh sách việc làm gợi ý cho CV hiện tại: tải theo trang, chấm lại, xóa.
export function useRecommendations(
  token: string | null,
  cvId: number | null,
  reloadKey: number,
) {
  const [recommendations, setRecommendations] = useState<JobRecommendation[]>(
    [],
  )
  const [industryFilter, setIndustryFilter] = useState<IndustryFilter | null>(
    null,
  )
  const [isLoading, setIsLoading] = useState(false)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  // Trang đang xem của danh sách gợi ý, gắn với CV đang có (id và reloadKey):
  // tải CV khác thì tự quay về trang đầu. Kèm thông tin phân trang backend trả về.
  const [pageState, setPageState] = useState<{ cvKey: string; page: number }>({
    cvKey: '',
    page: 1,
  })
  const [paging, setPaging] = useState({
    total: 0,
    pageSize: PAGE_SIZE,
    totalPages: 1,
  })

  const cvKey = `${cvId}-${reloadKey}`
  const page = pageState.cvKey === cvKey ? pageState.page : 1

  function setPage(nextPage: number) {
    setPageState({ cvKey, page: nextPage })
  }

  // Lưu danh sách và thông tin phân trang nhận từ backend.
  const applyList = useCallback((data: JobRecommendationList) => {
    setRecommendations(data.items)
    setIndustryFilter(data.industry_filter)
    setPaging({
      total: data.total,
      pageSize: data.page_size,
      totalPages: data.total_pages,
    })
  }, [])

  useEffect(() => {
    let isCancelled = false

    async function load() {
      if (!token || !cvId) {
        setRecommendations([])
        return
      }

      setIsLoading(true)
      setErrorMessage('')

      try {
        const data = await apiFetch<JobRecommendationList>(buildPath(page), {
          token,
        })

        // Trang đang xem vượt quá số trang (ví dụ vài tin vừa tạm dừng) thì
        // chuyển về trang cuối còn tin.
        if (
          !isCancelled &&
          data.items.length === 0 &&
          data.total > 0 &&
          page > data.total_pages
        ) {
          setPageState({ cvKey, page: data.total_pages })
          return
        }

        if (!isCancelled) {
          applyList(data)
        }
      } catch (error) {
        if (isCancelled) {
          return
        }

        setRecommendations([])
        setIndustryFilter(null)
        setErrorMessage(
          getErrorMessage(error, 'Không thể tải danh sách việc làm phù hợp.'),
        )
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
  }, [token, cvId, reloadKey, page, cvKey, applyList])

  // Chấm lại toàn bộ tin đang tuyển với CV hiện tại.
  async function refresh() {
    if (!token || isRefreshing) {
      return
    }

    setIsRefreshing(true)
    setErrorMessage('')

    try {
      // Chấm lại xong thì xem lại từ trang đầu, nơi có các tin điểm cao nhất.
      const data = await apiFetch<JobRecommendationList>(buildPath(1), {
        method: 'POST',
        token,
      })

      applyList(data)
      setPage(1)
    } catch (error) {
      setErrorMessage(
        getErrorMessage(error, 'Không thể làm mới danh sách việc làm phù hợp.'),
      )
    } finally {
      setIsRefreshing(false)
    }
  }

  // Bỏ danh sách đang giữ, dùng khi CV bị xóa.
  function reset() {
    setRecommendations([])
    setIndustryFilter(null)
    setErrorMessage('')
  }

  return {
    recommendations,
    industryFilter,
    isLoading,
    isRefreshing,
    errorMessage,
    page,
    ...paging,
    setPage,
    refresh,
    reset,
  }
}
