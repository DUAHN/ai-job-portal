// Địa chỉ backend. Nếu thiếu biến môi trường thì dùng địa chỉ local mặc định.
export const API_URL =
  import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

// Lỗi trả về từ backend, kèm mã HTTP để nơi gọi tự quyết định cách xử lý.
export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type ApiRequestOptions = {
  method?: string
  body?: unknown
  token?: string | null
  signal?: AbortSignal
}

// Đọc thông báo lỗi do FastAPI trả về trong trường detail.
async function readErrorMessage(response: Response): Promise<string> {
  const data = (await response.json().catch(() => null)) as {
    detail?: unknown
  } | null

  if (typeof data?.detail === 'string') {
    return data.detail
  }

  // Lỗi validation của FastAPI trả về detail dạng danh sách.
  if (Array.isArray(data?.detail)) {
    const first = data.detail[0] as { msg?: string } | undefined

    if (first?.msg) {
      return first.msg
    }
  }

  return 'Đã xảy ra lỗi. Vui lòng thử lại.'
}

// Gọi API backend và tự động gắn token, header, xử lý lỗi.
export async function apiFetch<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { method = 'GET', body, token, signal } = options

  const headers: Record<string, string> = {}

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response: Response

  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch {
    throw new ApiError(0, 'Không thể kết nối tới máy chủ.')
  }

  if (!response.ok) {
    throw new ApiError(response.status, await readErrorMessage(response))
  }

  // Các API trả về 204 không có nội dung.
  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

// Tải file lên backend. Không tự đặt Content-Type để trình duyệt tự thêm
// boundary cho multipart/form-data.
export async function apiUpload<T>(
  path: string,
  file: File,
  options: { token?: string | null } = {},
): Promise<T> {
  const { token } = options

  const formData = new FormData()
  formData.append('file', file)

  const headers: Record<string, string> = {}

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response: Response

  try {
    response = await fetch(`${API_URL}${path}`, {
      method: 'POST',
      headers,
      body: formData,
    })
  } catch {
    throw new ApiError(0, 'Không thể kết nối tới máy chủ.')
  }

  if (!response.ok) {
    throw new ApiError(response.status, await readErrorMessage(response))
  }

  return (await response.json()) as T
}

// Tải file từ backend về dưới dạng Blob để trình duyệt lưu lại.
export async function apiDownload(
  path: string,
  options: { token?: string | null } = {},
): Promise<Blob> {
  const { token } = options

  const headers: Record<string, string> = {}

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response: Response

  try {
    response = await fetch(`${API_URL}${path}`, { headers })
  } catch {
    throw new ApiError(0, 'Không thể kết nối tới máy chủ.')
  }

  if (!response.ok) {
    throw new ApiError(response.status, await readErrorMessage(response))
  }

  return await response.blob()
}
