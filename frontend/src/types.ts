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
  // available: tin còn nhận hồ sơ.
  // paused: nhà tuyển dụng đã tạm dừng tin.
  // unavailable: tài khoản nhà tuyển dụng đang bị khóa.
  job_availability: 'available' | 'paused' | 'unavailable'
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

// Một tài khoản trong trang quản trị.
export type AdminUser = {
  id: number
  email: string
  role: string
  is_active: boolean
  created_at: string
}

// Một tin tuyển dụng trong trang quản trị, gồm cả tin đã tạm dừng.
export type AdminJob = {
  id: number
  title: string
  company_name: string
  location: string | null
  employment_type: string | null
  is_active: boolean
  application_count: number
  created_at: string
}

// Số liệu tổng quan của hệ thống.
export type AdminOverview = {
  candidate_count: number
  employer_count: number
  admin_count: number
  locked_user_count: number
  active_job_count: number
  paused_job_count: number
  application_count: number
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

// CV của ứng viên đang đăng nhập.
export type CandidateCV = {
  id: number
  candidate_profile_id: number
  original_filename: string
  // completed: đã đọc được chữ. completed_ocr: PDF dạng ảnh, chữ đọc bằng OCR.
  // no_text: chưa lấy được chữ, kể cả bằng OCR.
  processing_status: string
  uploaded_at: string
  // Chỉ có ở API xem chi tiết CV.
  extracted_text?: string | null
}

// Một mục học vấn được trích xuất từ CV.
export type CVEducationEntry = {
  institution: string
  degree: string
  time_period: string
  details: string
}

// Một mục kinh nghiệm được trích xuất từ CV.
export type CVExperienceEntry = {
  position: string
  company: string
  time_period: string
  details: string
}

// Kết quả trích xuất thông tin có cấu trúc từ CV.
export type CVExtraction = {
  id: number
  cv_id: number
  skills: string[]
  education: CVEducationEntry[]
  experience: CVExperienceEntry[]
  professional_summary: string | null
  // Tên phương pháp trích xuất, ví dụ rule-based-v1.
  model_name: string | null
  extracted_at: string
}

// Một ngành kèm xác suất mô hình gán cho ngành đó.
export type IndustryScore = {
  label: string
  // Tên tiếng Việt của ngành.
  label_name: string
  // Xác suất từ 0 đến 1.
  confidence: number
}

// Nhóm ngành của CV do mô hình phân loại dự đoán.
export type CVClassification = {
  id: number
  cv_id: number
  label: string
  label_name: string
  confidence: number
  // Các ngành có xác suất cao nhất, sắp giảm dần.
  top_labels: IndustryScore[]
  // Độ tin cậy có đạt ngưỡng min_confidence của bộ lọc ngành không.
  is_confident: boolean
  min_confidence: number
  model_name: string | null
  classified_at: string
}

// Điểm phù hợp giữa CV của ứng viên và một tin tuyển dụng.
export type JobMatch = {
  id: number
  cv_id: number
  job_id: number
  // Ba điểm số đều nằm trong khoảng 0 đến 100.
  semantic_score: number
  skill_score: number
  overall_score: number
  matched_skills: string[]
  missing_skills: string[]
  // Lời giải thích do LLM sinh ra, null khi chưa sinh hoặc điểm vừa đổi.
  explanation: string | null
  // Tên cách tính đã dùng, ví dụ tên mô hình sinh vector.
  model_name: string | null
  created_at: string
}

// Lời giải thích bằng AI cho điểm phù hợp với một tin tuyển dụng.
// ready: đã có lời giải thích. unavailable: backend chưa bật AI.
// failed: AI đang lỗi, có thể thử lại sau.
export type JobMatchExplanation = {
  job_id: number
  status: 'ready' | 'unavailable' | 'failed'
  explanation: string | null
  message: string | null
}

// Một việc làm được gợi ý cho ứng viên, kèm điểm phù hợp với CV hiện tại.
export type JobRecommendation = {
  job_id: number
  title: string
  company_name: string
  location: string | null
  employment_type: string | null
  semantic_score: number
  skill_score: number
  overall_score: number
  matched_skills: string[]
  missing_skills: string[]
  model_name: string | null
  created_at: string
}

// Thông tin về việc lọc tin tuyển dụng theo nhóm ngành của CV.
export type IndustryFilter = {
  applied: boolean
  // applied, no_classification, low_confidence, model_unavailable,
  // too_few_jobs.
  reason: string
  labels: { label: string; label_name: string }[]
  total_jobs: number
  kept_jobs: number
}

// Một trang của danh sách việc làm gợi ý, sắp theo điểm phù hợp giảm dần.
// total là tổng số tin gợi ý, không phải số tin trong trang.
export type JobRecommendationList = {
  items: JobRecommendation[]
  total: number
  page: number
  page_size: number
  total_pages: number
  industry_filter: IndustryFilter | null
}
