import api from './client'
import { LoginCredentials, RegisterData, AuthResponse, User } from '@/types'

/**
 * Authentication API functions.
 * 
 * These functions work with the secure backend authentication system:
 * - Tokens are sent as httpOnly cookies (handled automatically)
 * - Response body also contains tokens for non-browser clients
 * - Logout blacklists tokens server-side
 */

export const authApi = {
    /**
     * Login with email and password.
     * Returns tokens in response body and sets httpOnly cookies.
     */
    login: async (credentials: LoginCredentials): Promise<AuthResponse> => {
        const response = await api.post<AuthResponse>('/auth/login/', credentials)
        return response.data
    },

    /**
     * Register a new user.
     * Returns tokens in response body and sets httpOnly cookies.
     */
    register: async (data: RegisterData): Promise<AuthResponse> => {
        const response = await api.post<AuthResponse>('/auth/register/', data)
        return response.data
    },

    /**
     * Logout and invalidate tokens.
     * This calls the backend to:
     * 1. Blacklist the refresh token
     * 2. Blacklist the current access token
     * 3. Clear httpOnly cookies
     * 
     * Even if the API call fails, local state should be cleared.
     */
    logout: async (refreshToken?: string): Promise<void> => {
        await api.post('/auth/logout/', refreshToken ? { refresh: refreshToken } : {})
    },

    /**
     * Refresh access token using refresh token.
     * Can use cookie or body-provided refresh token.
     * Returns new access token and rotates refresh token.
     */
    refreshToken: async (refreshToken?: string): Promise<{ 
        access: string
        refresh: string
        access_expiry: number 
    }> => {
        const response = await api.post<{ 
            access: string
            refresh: string
            access_expiry: number 
        }>('/auth/refresh/', refreshToken ? { refresh: refreshToken } : {})
        return response.data
    },

    /**
     * Get current authenticated user.
     * Uses httpOnly cookie for authentication.
     */
    getCurrentUser: async (): Promise<User> => {
        const response = await api.get<User>('/auth/me/')
        return response.data
    },

    /**
     * Change user password.
     */
    changePassword: async (data: {
        old_password: string
        new_password: string
        new_password_confirm: string
    }): Promise<void> => {
        await api.post('/auth/change-password/', data)
    },

    /**
     * Get GitHub OAuth authorization URL.
     */
    getGitHubAuthUrl: async (): Promise<{ authorization_url: string }> => {
        const response = await api.get<{ authorization_url: string }>('/github/auth/')
        return response.data
    },

    /**
     * Disconnect GitHub account.
     */
    disconnectGithub: async (): Promise<void> => {
        await api.post('/github/disconnect/')
    },

    /**
     * Delete user account permanently.
     * Requires password confirmation.
     */
    deleteAccount: async (password: string): Promise<{ message: string; details: string }> => {
        const response = await api.delete<{ message: string; details: string }>('/auth/delete-account/', {
            data: { password }
        })
        return response.data
    },
}
