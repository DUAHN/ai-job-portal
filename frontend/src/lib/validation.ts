// Các quy tắc kiểm tra dữ liệu nhập, khớp với validator ở backend.
// Kiểm tra ở frontend chỉ để báo lỗi sớm và rõ ràng; backend vẫn kiểm tra lại.

export const MINIMUM_PASSWORD_LENGTH = 8

const PHONE_PATTERN = /^[0-9+\-\s().]{8,20}$/
const WEBSITE_PATTERN = /^https?:\/\/\S+$/i

// Lỗi của từng trường, khóa là tên trường trong form.
export type FieldErrors = Record<string, string>

export function validateRequired(
  value: string,
  fieldLabel: string,
): string | null {
  return value.trim() ? null : `${fieldLabel} không được để trống`
}

export function validateEmail(value: string): string | null {
  const cleaned = value.trim()

  if (!cleaned) {
    return 'Email không được để trống'
  }

  // Kiểm tra tối thiểu, phần còn lại để backend và thuộc tính type="email" lo.
  if (!cleaned.includes('@') || cleaned.startsWith('@')) {
    return 'Email không hợp lệ'
  }

  return null
}

export function validatePassword(value: string): string | null {
  if (!value) {
    return 'Mật khẩu không được để trống'
  }

  if (value.length < MINIMUM_PASSWORD_LENGTH) {
    return `Mật khẩu phải có ít nhất ${MINIMUM_PASSWORD_LENGTH} ký tự`
  }

  return null
}

export function validatePasswordConfirmation(
  password: string,
  confirmation: string,
): string | null {
  if (!confirmation) {
    return 'Vui lòng nhập lại mật khẩu'
  }

  return password === confirmation ? null : 'Hai mật khẩu không khớp'
}

// Số điện thoại không bắt buộc, nhưng đã nhập thì phải đúng định dạng.
export function validatePhone(value: string): string | null {
  const cleaned = value.trim()

  if (!cleaned) {
    return null
  }

  return PHONE_PATTERN.test(cleaned)
    ? null
    : 'Số điện thoại chỉ gồm chữ số và có từ 8 đến 20 ký tự'
}

export function validateWebsite(value: string): string | null {
  const cleaned = value.trim()

  if (!cleaned) {
    return null
  }

  return WEBSITE_PATTERN.test(cleaned)
    ? null
    : 'Website phải bắt đầu bằng http:// hoặc https://'
}

// Bỏ các trường không có lỗi để form chỉ cần kiểm tra số lượng khóa còn lại.
export function collectErrors(
  candidates: Record<string, string | null>,
): FieldErrors {
  const errors: FieldErrors = {}

  for (const [field, message] of Object.entries(candidates)) {
    if (message) {
      errors[field] = message
    }
  }

  return errors
}

// Viền đỏ cho ô đang có lỗi, viền xám cho ô bình thường.
export function fieldClassName(hasError: boolean): string {
  const base =
    'w-full rounded-lg border px-3 py-2 outline-none focus:ring-2'

  return hasError
    ? `${base} border-red-400 focus:border-red-500 focus:ring-red-100`
    : `${base} border-slate-300 focus:border-blue-500 focus:ring-blue-100`
}
