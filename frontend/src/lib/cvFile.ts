// Các quy tắc kiểm tra file CV ở phía trình duyệt. Backend vẫn kiểm tra lại,
// phần này chỉ giúp báo lỗi sớm cho người dùng.

export const CV_MAX_SIZE_MB = 5
export const CV_MAX_SIZE_BYTES = CV_MAX_SIZE_MB * 1024 * 1024
export const CV_ACCEPT = 'application/pdf,.pdf'

// Trả về thông báo lỗi, hoặc chuỗi rỗng nếu file hợp lệ.
export function getCVFileError(file: File): string {
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    return 'Chỉ chấp nhận file PDF.'
  }

  if (file.size === 0) {
    return 'File rỗng, vui lòng chọn file khác.'
  }

  if (file.size > CV_MAX_SIZE_BYTES) {
    return `File vượt quá dung lượng cho phép (${CV_MAX_SIZE_MB} MB).`
  }

  return ''
}

// Nhãn hiển thị cho trạng thái xử lý CV.
export function getCVStatusDisplay(processingStatus: string): {
  label: string
  badgeClassName: string
  note: string
} {
  if (processingStatus === 'completed') {
    return {
      label: 'Đã đọc được nội dung',
      badgeClassName: 'bg-green-100 text-green-800',
      note: '',
    }
  }

  if (processingStatus === 'completed_ocr') {
    return {
      label: 'Đã đọc bằng OCR',
      badgeClassName: 'bg-amber-100 text-amber-800',
      note:
        'File này là PDF dạng ảnh nên hệ thống đọc chữ bằng OCR. Nội dung có ' +
        'thể sai chính tả hoặc thiếu dấu, hãy kiểm tra lại phần thông tin ' +
        'trích xuất bên dưới. Bản PDF xuất từ Word hoặc Google Docs sẽ cho ' +
        'kết quả chính xác hơn.',
    }
  }

  if (processingStatus === 'no_text') {
    return {
      label: 'Chưa đọc được chữ',
      badgeClassName: 'bg-amber-100 text-amber-800',
      note:
        'File này là PDF dạng ảnh và hệ thống chưa đọc được chữ trong đó. ' +
        'Hãy tải lên bản PDF xuất từ Word hoặc Google Docs, hoặc bản scan ' +
        'rõ nét hơn.',
    }
  }

  return {
    label: processingStatus,
    badgeClassName: 'bg-slate-200 text-slate-700',
    note: '',
  }
}

// Đổi dung lượng sang dạng dễ đọc, ví dụ "1.2 MB".
export function formatFileSize(sizeInBytes: number): string {
  if (sizeInBytes < 1024) {
    return `${sizeInBytes} B`
  }

  if (sizeInBytes < 1024 * 1024) {
    return `${(sizeInBytes / 1024).toFixed(0)} KB`
  }

  return `${(sizeInBytes / (1024 * 1024)).toFixed(1)} MB`
}
