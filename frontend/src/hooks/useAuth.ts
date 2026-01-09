import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { authApi } from '@/api'
import { useAuthStore } from '@/stores/authStore'
import { LoginCredentials, RegisterData } from '@/types'
import { useNavigate } from 'react-router-dom'
import { useCallback } from 'react'

/**
 * Authentication hook providing secure login, logout, and registration functionality.
 * 
 * This hook ensures:
 * - Proper token management with backend blacklisting
 * - Complete cache cleanup on logout
 * - Cross-tab synchronization
 * - Secure state transitions
 */
export function useAuth() {
    const { 
        user, 
        isAuthenticated, 
        login: storeLogin, 
        logout: storeLogout, 
        refreshToken,
        accessToken 
    } = useAuthStore()
    const queryClient = useQueryClient()
    const navigate = useNavigate()

    const loginMutation = useMutation({
        mutationFn: (credentials: LoginCredentials) => authApi.login(credentials),
        onMutate: () => {
            // Clear any previous user's data before login
            queryClient.clear()
        },
        onSuccess: (data) => {
            // Store tokens and user with expiry
            storeLogin(data.user, data.access, data.refresh, data.access_expiry)
            
            // Navigate based on user type
            if (data.user.user_type === 'developer') {
                navigate('/developer/profile')
            } else {
                navigate('/company/dashboard')
            }
        },
        onError: () => {
            // Ensure clean state on login failure
            storeLogout()
        }
    })

    const registerMutation = useMutation({
        mutationFn: (data: RegisterData) => authApi.register(data),
        onMutate: () => {
            // Clear any previous data
            queryClient.clear()
        },
        onSuccess: (data) => {
            storeLogin(data.user, data.access, data.refresh, data.access_expiry)
            
            // Navigate based on user type
            if (data.user.user_type === 'developer') {
                navigate('/developer/profile')
            } else {
                navigate('/company/dashboard')
            }
        },
        onError: () => {
            storeLogout()
        }
    })

    /**
     * Secure logout that:
     * 1. Calls backend to blacklist tokens
     * 2. Clears React Query cache
     * 3. Clears local auth state
     * 4. Navigates to login
     */
    const logoutMutation = useMutation({
        mutationFn: async () => {
            // Always try to call logout API, even if it fails
            // This ensures server-side token blacklisting
            if (refreshToken || accessToken) {
                try {
                    await authApi.logout(refreshToken || '')
                } catch (error) {
                    // Log but don't throw - we still want to clear local state
                    console.warn('Logout API call failed:', error)
                }
            }
        },
        onSettled: () => {
            // Always clear local state regardless of API result
            // Clear React Query cache FIRST to prevent stale data
            queryClient.cancelQueries()
            queryClient.clear()
            
            // Then clear auth store
            storeLogout()
            
            // Navigate to login
            navigate('/login')
        },
    })

    /**
     * Logout function that should be called from UI components.
     * Ensures complete cleanup and proper navigation.
     */
    const performLogout = useCallback(() => {
        logoutMutation.mutate()
    }, [logoutMutation])

    return {
        user,
        isAuthenticated,
        login: loginMutation.mutate,
        loginAsync: loginMutation.mutateAsync,
        isLoggingIn: loginMutation.isPending,
        loginError: loginMutation.error,
        register: registerMutation.mutate,
        registerAsync: registerMutation.mutateAsync,
        isRegistering: registerMutation.isPending,
        registerError: registerMutation.error,
        logout: performLogout,
        isLoggingOut: logoutMutation.isPending,
    }
}

/**
 * Hook to fetch and sync current user data.
 * Validates the session and updates local state.
 */
export function useCurrentUser() {
    const { isAuthenticated, setUser, accessToken, logout } = useAuthStore()
    const queryClient = useQueryClient()

    return useQuery({
        queryKey: ['currentUser'],
        queryFn: async () => {
            try {
                const user = await authApi.getCurrentUser()
                setUser(user)
                return user
            } catch (error: unknown) {
                // If unauthorized, clear auth state
                if (error && typeof error === 'object' && 'response' in error) {
                    const axiosError = error as { response?: { status?: number } }
                    if (axiosError.response?.status === 401) {
                        queryClient.clear()
                        logout()
                    }
                }
                throw error
            }
        },
        // Only fetch if authenticated and has a token (memory or cookie will be used)
        enabled: isAuthenticated,
        staleTime: 5 * 60 * 1000, // 5 minutes
        retry: (failureCount, error: unknown) => {
            // Don't retry on 401 errors
            if (error && typeof error === 'object' && 'response' in error) {
                const axiosError = error as { response?: { status?: number } }
                if (axiosError.response?.status === 401) {
                    return false
                }
            }
            return failureCount < 2
        },
    })
}

