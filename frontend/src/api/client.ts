import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/stores/authStore'

/**
 * Axios API client configured for secure authentication.
 * 
 * Features:
 * - Sends httpOnly cookies automatically (withCredentials)
 * - Falls back to Authorization header for API clients
 * - Handles token refresh with proper error handling
 * - Prevents infinite refresh loops
 */

// Use environment variable for API URL, fallback to relative path for same-origin
const API_BASE_URL = import.meta.env.VITE_API_URL 
    ? `${import.meta.env.VITE_API_URL}/api/v1`
    : '/api/v1'

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
    withCredentials: true, // Essential for httpOnly cookies
})

// Track refresh attempts to prevent infinite loops
let isRefreshing = false
let failedQueue: Array<{
    resolve: (value: unknown) => void
    reject: (error: unknown) => void
}> = []

const processQueue = (error: AxiosError | null, token: string | null = null) => {
    failedQueue.forEach((prom) => {
        if (error) {
            prom.reject(error)
        } else {
            prom.resolve(token)
        }
    })
    failedQueue = []
}

// Request interceptor - attach JWT token from memory (cookies are sent automatically)
api.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
        const token = useAuthStore.getState().accessToken
        
        // Only add Authorization header if we have a token in memory
        // httpOnly cookies will be sent automatically via withCredentials
        if (token && config.headers) {
            config.headers.Authorization = `Bearer ${token}`
        }
        
        return config
    },
    (error) => {
        return Promise.reject(error)
    }
)

// Response interceptor - handle 401 and token refresh
api.interceptors.response.use(
    (response) => response,
    async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

        // Transform server errors into user-friendly messages
        if (error.response?.status && error.response.status >= 500) {
            error.message = 'Server error. Please try again later or contact support if the problem persists.'
            if (error.response.data && typeof error.response.data === 'object') {
                const data = error.response.data as Record<string, unknown>
                if (!data.detail && !data.message) {
                    data.detail = 'An unexpected server error occurred. Please try again.'
                }
            }
        }

        // Skip 401 handling for auth endpoints
        const isAuthEndpoint = originalRequest?.url?.includes('/auth/login') ||
            originalRequest?.url?.includes('/auth/register') ||
            originalRequest?.url?.includes('/auth/refresh') ||
            originalRequest?.url?.includes('/auth/logout')

        if (isAuthEndpoint) {
            return Promise.reject(error)
        }

        // Handle 401 - token expired or invalid
        if (error.response?.status === 401 && !originalRequest._retry) {
            if (isRefreshing) {
                // Already refreshing - queue this request
                return new Promise((resolve, reject) => {
                    failedQueue.push({ resolve, reject })
                }).then((token) => {
                    if (originalRequest.headers && token) {
                        originalRequest.headers.Authorization = `Bearer ${token}`
                    }
                    return api(originalRequest)
                })
            }

            originalRequest._retry = true
            isRefreshing = true

            const { refreshToken, setAccessToken, logout } = useAuthStore.getState()

            try {
                // Try to refresh - will use cookie if no refreshToken in memory
                const response = await axios.post('/api/v1/auth/refresh/', 
                    refreshToken ? { refresh: refreshToken } : {},
                    { withCredentials: true }
                )
                
                const { access, access_expiry } = response.data
                
                // Update store with new token
                setAccessToken(access, access_expiry)
                
                // Process queued requests
                processQueue(null, access)
                
                // Retry original request
                if (originalRequest.headers) {
                    originalRequest.headers.Authorization = `Bearer ${access}`
                }
                return api(originalRequest)
                
            } catch (refreshError) {
                // Refresh failed - logout user
                processQueue(refreshError as AxiosError, null)
                
                // Clear auth state
                logout()
                
                // Only redirect if we were previously authenticated
                if (useAuthStore.getState().isAuthenticated || refreshToken) {
                    window.location.href = '/login'
                }
                
                return Promise.reject(refreshError)
            } finally {
                isRefreshing = false
            }
        }

        return Promise.reject(error)
    }
)

export default api
