// Dòng báo lỗi nhỏ nằm ngay dưới ô nhập.
function FieldError({ message }: { message?: string }) {
  if (!message) {
    return null
  }

  return (
    <p role="alert" className="mt-1 text-sm text-red-700">
      {message}
    </p>
  )
}

export default FieldError
