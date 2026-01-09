import { Navigate } from 'react-router-dom'
import { useAuthStore } from '@/stores/authStore'
import { LoadingState } from '@/components/ui'
import { ReactNode } from 'react'

interface ProtectedRouteProps {
    children: ReactNode
    requireAuth?: boolean
    requiredUserType?: 'developer' | 'company'
    redirectTo?: string
}

export function ProtectedRoute({
    children,
    requireAuth = true,
    requiredUserType,
    redirectTo = '/login',
}: ProtectedRouteProps) {
    const { isAuthenticated, user, isLoading } = useAuthStore()

    if (isLoading) {
        return <LoadingState message="Loading..." />
    }

    // If auth is required but user is not authenticated
    if (requireAuth && !isAuthenticated) {
        return <Navigate to={redirectTo} replace />
    }

    // If user type is required but doesn't match
    if (requiredUserType && user?.user_type !== requiredUserType) {
        // Redirect to appropriate dashboard based on user type
        const userDashboard = user?.user_type === 'developer'
            ? '/developer/profile'
            : '/company/dashboard'
        return <Navigate to={userDashboard} replace />
    }

    return <>{children}</>
}
