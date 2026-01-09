import { Routes, Route, Navigate } from 'react-router-dom'
import { DashboardLayout, PublicLayout } from './components/layout'
import { ProtectedRoute } from './components/ProtectedRoute'
import { ErrorBoundary } from './components/ErrorBoundary'
import { useAuthStore } from './stores/authStore'
import { useCurrentUser } from './hooks'

// Public pages
import Landing from './pages/Landing'
import Login from './pages/Login'
import Register from './pages/Register'

// Developer pages
import {
    DeveloperProfile,
    DeveloperRepositories,
    DeveloperMatches,
    DeveloperInsights,
    DeveloperSettings,
    RepositoryDetail,
    DeveloperConversations,
    DeveloperConversationDetail,
} from './pages/developer'

// Company pages
import {
    CompanyDashboard,
    PostJob,
    CompanyJobs,
    CompanySettings,
    JobMatches,
    SearchDevelopers,
    ViewDeveloperProfile,
    CompanyConversations,
    CompanyConversationDetail,
} from './pages/company'

// Shared pages
import Notifications from './pages/Notifications'
import NotificationSettings from './pages/NotificationSettings'

function App() {
    const { isAuthenticated, user } = useAuthStore()

    // Fetch current user data if authenticated
    useCurrentUser()

    return (
        <Routes>
            {/* Public routes */}
            <Route element={<PublicLayout />}>
                <Route path="/" element={<Landing />} />
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
            </Route>

            {/* Developer routes */}
            <Route
                path="/developer"
                element={
                    <ProtectedRoute requiredUserType="developer">
                        <ErrorBoundary>
                            <DashboardLayout />
                        </ErrorBoundary>
                    </ProtectedRoute>
                }
            >
                <Route index element={<Navigate to="/developer/profile" replace />} />
                <Route path="profile" element={<DeveloperProfile />} />
                <Route path="repositories" element={<DeveloperRepositories />} />
                <Route path="repositories/:id" element={<RepositoryDetail />} />
                <Route path="matches" element={<DeveloperMatches />} />
                <Route path="conversations" element={<DeveloperConversations />} />
                <Route path="conversations/:conversationId" element={<DeveloperConversationDetail />} />
                <Route path="insights" element={<DeveloperInsights />} />
                <Route path="settings" element={<DeveloperSettings />} />
                <Route path="notifications" element={<Notifications />} />
                <Route path="settings/notifications" element={<NotificationSettings />} />
            </Route>

            {/* Company routes */}
            <Route
                path="/company"
                element={
                    <ProtectedRoute requiredUserType="company">
                        <DashboardLayout />
                    </ProtectedRoute>
                }
            >
                <Route index element={<Navigate to="/company/dashboard" replace />} />
                <Route path="dashboard" element={<CompanyDashboard />} />
                <Route path="jobs" element={<CompanyJobs />} />
                <Route path="jobs/new" element={<PostJob />} />
                <Route path="jobs/:jobId/matches" element={<JobMatches />} />
                <Route path="search" element={<SearchDevelopers />} />
                <Route path="developers/:developerId" element={<ViewDeveloperProfile />} />
                <Route path="conversations" element={<CompanyConversations />} />
                <Route path="conversations/:conversationId" element={<CompanyConversationDetail />} />
                <Route path="settings" element={<CompanySettings />} />
                <Route path="notifications" element={<Notifications />} />
                <Route path="settings/notifications" element={<NotificationSettings />} />
            </Route>

            {/* Redirect authenticated users from root */}
            <Route
                path="*"
                element={
                    isAuthenticated ? (
                        <Navigate
                            to={user?.user_type === 'developer' ? '/developer/profile' : '/company/dashboard'}
                            replace
                        />
                    ) : (
                        <Navigate to="/" replace />
                    )
                }
            />
        </Routes>
    )
}

export default App
