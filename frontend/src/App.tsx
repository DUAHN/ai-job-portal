import { Route, Routes } from 'react-router-dom'

import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import AdminPage from './pages/AdminPage'
import CandidateApplicationsPage from './pages/CandidateApplicationsPage'
import CandidateCVPage from './pages/CandidateCVPage'
import EmployerJobsPage from './pages/EmployerJobsPage'
import ForbiddenPage from './pages/ForbiddenPage'
import HomePage from './pages/HomePage'
import JobDetailPage from './pages/JobDetailPage'
import JobsPage from './pages/JobsPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import ProfilePage from './pages/ProfilePage'

// Bảng định tuyến của toàn bộ website.
function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {/* Trang công khai */}
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/jobs/:jobId" element={<JobDetailPage />} />
        <Route path="/forbidden" element={<ForbiddenPage />} />

        {/* Trang cần đăng nhập */}
        <Route element={<ProtectedRoute />}>
          <Route path="/profile" element={<ProfilePage />} />
        </Route>

        {/* Trang riêng của ứng viên */}
        <Route element={<ProtectedRoute allowedRoles={['candidate']} />}>
          <Route
            path="/candidate/applications"
            element={<CandidateApplicationsPage />}
          />
          <Route path="/candidate/cv" element={<CandidateCVPage />} />
        </Route>

        {/* Trang riêng của nhà tuyển dụng */}
        <Route element={<ProtectedRoute allowedRoles={['employer']} />}>
          <Route path="/employer/jobs" element={<EmployerJobsPage />} />
        </Route>

        {/* Trang riêng của quản trị viên */}
        <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
          <Route path="/admin" element={<AdminPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
