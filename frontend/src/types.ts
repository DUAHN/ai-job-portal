// Việc làm công khai hiển thị cho ứng viên và khách.
export type PublicJob = {
  id: number
  title: string
  description: string
  requirements: string
  location: string | null
  employment_type: string | null
  company_name: string
  created_at: string
}

// Một trang kết quả tìm kiếm việc làm.
export type PublicJobPage = {
  items: PublicJob[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// Các giá trị có sẵn cho bộ lọc việc làm (chỉ gồm giá trị đang được dùng).
export type JobFilterOptions = {
  locations: string[]
  employment_types: string[]
}

// Các giá trị nhà tuyển dụng được chọn khi đăng hoặc sửa tin.
export type JobOptions = {
  locations: string[]
  employment_types: string[]
}

// Việc làm thuộc doanh nghiệp đang đăng nhập.
export type EmployerJob = {
  id: number
  employer_profile_id: number
  title: string
  description: string
  requirements: string
  location: string | null
  employment_type: string | null
  is_active: boolean
  created_at: string
}

// Một đơn ứng tuyển trong danh sách của ứng viên.
export type CandidateApplication = {
  id: number
  job_id: number
  title: string
  company_name: string
  location: string | null
  employment_type: string | null
  // false nghĩa là nhà tuyển dụng đã tạm dừng tin này.
  job_is_active: boolean
  status: string
  applied_at: string
}

// Một ứng viên hiển thị cho nhà tuyển dụng.
export type EmployerApplication = {
  id: number
  candidate_profile_id: number
  full_name: string
  email: string
  location: string | null
  status: string
  applied_at: string
}

export type CandidateProfile = {
  id: number
  user_id: number
  full_name: string
  phone: string | null
  location: string | null
  bio: string | null
}

export type EmployerProfile = {
  id: number
  user_id: number
  company_name: string
  website: string | null
  location: string | null
  description: string | null
}
