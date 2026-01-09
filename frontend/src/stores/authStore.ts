/**
 * Secure Authentication Store
 * 
 * This store manages authentication state with proper security considerations:
 * - Separates sensitive tokens from UI state
 * - Provides session versioning to detect stale auth across tabs
 * - Handles logout with complete state cleanup
 * - Supports token refresh without full state reset
 */

import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import { User } from '@/types'

// Session version for cross-tab synchronization
const generateSessionVersion = () => Date.now().toString(36) + Math.random().toString(36).substr(2)

interface AuthState {
    // User data (safe to persist)
    user: User | null
    isAuthenticated: boolean
    isLoading: boolean
    
    // Session tracking for cross-tab sync
    sessionVersion: string | null
    
    // Token state - kept in memory, actual tokens are in httpOnly cookies
    accessToken: string | null
    refreshToken: string | null
    accessExpiry: number | null

    // Actions
    setUser: (user: User | null) => void
    setTokens: (access: string, refresh: string, expiry?: number) => void
    setAccessToken: (access: string, expiry?: number) => void
    login: (user: User, access: string, refresh: string, expiry?: number) => void
    logout: () => void
    setLoading: (loading: boolean) => void
    clearAuth: () => void
    
    // Session management
    getSessionVersion: () => string | null
}

// Custom storage that excludes tokens from persistence for security
const secureStorage = createJSONStorage(() => ({
    getItem: (name: string) => {
        const value = localStorage.getItem(name)
        if (!value) return null
        
        try {
            const parsed = JSON.parse(value)
            // Remove tokens from retrieved state - they should come from server/cookies
            if (parsed.state) {
                delete parsed.state.accessToken
                delete parsed.state.refreshToken
                delete parsed.state.accessExpiry
            }
            return JSON.stringify(parsed)
        } catch {
            return value
        }
    },
    setItem: (name: string, value: string) => {
        try {
            const parsed = JSON.parse(value)
            // Don't persist tokens to localStorage
            if (parsed.state) {
                delete parsed.state.accessToken
                delete parsed.state.refreshToken
                delete parsed.state.accessExpiry
            }
            localStorage.setItem(name, JSON.stringify(parsed))
        } catch {
            localStorage.setItem(name, value)
        }
    },
    removeItem: (name: string) => localStorage.removeItem(name),
}))

const initialState = {
    user: null,
    isAuthenticated: false,
    isLoading: true,
    sessionVersion: null,
    accessToken: null,
    refreshToken: null,
    accessExpiry: null,
}

export const useAuthStore = create<AuthState>()(
    persist(
        (set, get) => ({
            ...initialState,

            setUser: (user) => set({ 
                user, 
                isAuthenticated: !!user, 
                isLoading: false 
            }),

            setTokens: (access, refresh, expiry) => set({
                accessToken: access,
                refreshToken: refresh,
                accessExpiry: expiry ?? null,
                isAuthenticated: true
            }),

            setAccessToken: (access, expiry) => set({ 
                accessToken: access,
                accessExpiry: expiry ?? null 
            }),

            login: (user, access, refresh, expiry) => {
                const sessionVersion = generateSessionVersion()
                set({
                    user,
                    accessToken: access,
                    refreshToken: refresh,
                    accessExpiry: expiry ?? null,
                    isAuthenticated: true,
                    isLoading: false,
                    sessionVersion,
                })
                
                // Notify other tabs about the new session
                try {
                    localStorage.setItem('reporecruit-auth-event', JSON.stringify({
                        type: 'login',
                        sessionVersion,
                        timestamp: Date.now()
                    }))
                } catch {
                    // Ignore localStorage errors
                }
            },

            logout: () => {
                // Generate logout event for cross-tab sync
                const logoutEvent = JSON.stringify({
                    type: 'logout',
                    timestamp: Date.now()
                })
                
                // Clear all state completely
                set({
                    ...initialState,
                    isLoading: false,
                    sessionVersion: null,
                })
                
                // Clear all auth-related storage
                try {
                    localStorage.removeItem('reporecruit-auth')
                    localStorage.setItem('reporecruit-auth-event', logoutEvent)
                    // Clear session storage as well
                    sessionStorage.clear()
                } catch {
                    // Ignore storage errors
                }
            },

            clearAuth: () => {
                set({
                    ...initialState,
                    isLoading: false,
                })
            },

            setLoading: (loading) => set({ isLoading: loading }),

            getSessionVersion: () => get().sessionVersion,
        }),
        {
            name: 'reporecruit-auth',
            storage: secureStorage,
            partialize: (state) => ({
                // Only persist non-sensitive state
                user: state.user,
                isAuthenticated: state.isAuthenticated,
                sessionVersion: state.sessionVersion,
            }),
            onRehydrateStorage: () => (state) => {
                if (state) {
                    state.isLoading = false
                    // Tokens are NOT rehydrated - they come from memory or httpOnly cookies
                }
            },
        }
    )
)

// Cross-tab synchronization
if (typeof window !== 'undefined') {
    // Listen for storage events from other tabs
    window.addEventListener('storage', (event) => {
        if (event.key === 'reporecruit-auth-event' && event.newValue) {
            try {
                const authEvent = JSON.parse(event.newValue)
                
                if (authEvent.type === 'logout') {
                    // Another tab logged out - clear this tab's state too
                    useAuthStore.getState().clearAuth()
                    // Redirect to login if on a protected page
                    if (window.location.pathname.startsWith('/developer') || 
                        window.location.pathname.startsWith('/company')) {
                        window.location.href = '/login'
                    }
                } else if (authEvent.type === 'login') {
                    // Another tab logged in - reload to get fresh state
                    if (window.location.pathname === '/login' || 
                        window.location.pathname === '/register') {
                        window.location.reload()
                    }
                }
            } catch {
                // Ignore parse errors
            }
        }
    })
}

// Type export for external use
export type { AuthState }
