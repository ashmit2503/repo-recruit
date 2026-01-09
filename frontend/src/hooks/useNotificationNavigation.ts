/**
 * Hook for handling notification click navigation with validation.
 * 
 * This hook provides a robust navigation flow that:
 * 1. Validates the target resource exists
 * 2. Handles deleted/expired/unauthorized resources gracefully
 * 3. Marks notifications as read
 * 4. Shows appropriate error messages
 * 5. Supports URL highlighting for match resources
 */

import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { notificationsApi, type NotificationTargetResolution } from '@/api/notifications'
import { useNotificationStore } from '@/stores/notificationStore'
import { buildNotificationUrl, requiresValidation, getFallbackUrl } from '@/utils/notificationActions'
import type { Notification } from '@/types'

interface UseNotificationNavigationOptions {
    /** Show toast messages for navigation results */
    showToasts?: boolean
    /** Custom toast handler */
    onToast?: (message: string, type: 'success' | 'error' | 'warning' | 'info') => void
    /** Close dropdown/panel after navigation */
    onNavigationStart?: () => void
    /** Called when navigation completes */
    onNavigationComplete?: (success: boolean, notification: Notification) => void
}

interface NavigationResult {
    success: boolean
    url: string
    message?: string
    resourceStatus?: NotificationTargetResolution['resource_status']
}

export function useNotificationNavigation(options: UseNotificationNavigationOptions = {}) {
    const {
        showToasts = true,
        onToast,
        onNavigationStart,
        onNavigationComplete,
    } = options

    const navigate = useNavigate()
    const { markAsRead } = useNotificationStore()
    const [isNavigating, setIsNavigating] = useState(false)
    const [navigationError, setNavigationError] = useState<string | null>(null)

    /**
     * Show a toast notification if configured
     */
    const showToast = useCallback((message: string, type: 'success' | 'error' | 'warning' | 'info') => {
        if (showToasts && onToast) {
            onToast(message, type)
        }
    }, [showToasts, onToast])

    /**
     * Navigate to a notification's target with full validation
     */
    const navigateToNotification = useCallback(async (notification: Notification): Promise<NavigationResult> => {
        setIsNavigating(true)
        setNavigationError(null)
        onNavigationStart?.()

        try {
            // Mark as read if not already
            if (!notification.is_read) {
                try {
                    await markAsRead(notification.id)
                } catch (error) {
                    console.warn('Failed to mark notification as read:', error)
                    // Don't block navigation for this
                }
            }

            // Check if this notification type needs validation
            const needsValidation = requiresValidation(notification)

            if (needsValidation) {
                // Validate target resource with backend
                try {
                    const resolution = await notificationsApi.resolveTarget(notification.id)

                    if (!resolution.valid) {
                        // Resource doesn't exist or user doesn't have access
                        const fallbackUrl = resolution.fallback_url || getFallbackUrl(notification)
                        
                        // Show appropriate message based on status
                        const statusMessages: Record<string, string> = {
                            deleted: 'This resource has been removed.',
                            expired: 'This job posting is no longer active.',
                            unauthorized: 'You don\'t have access to this resource.',
                            filled: 'This position has been filled.',
                            inactive: 'This job posting is currently inactive.',
                            not_found: 'The resource could not be found.',
                        }
                        
                        const message = resolution.message || statusMessages[resolution.resource_status] || 'Resource unavailable'
                        showToast(message, 'warning')
                        
                        navigate(fallbackUrl)
                        
                        setIsNavigating(false)
                        onNavigationComplete?.(false, notification)
                        
                        return {
                            success: false,
                            url: fallbackUrl,
                            message,
                            resourceStatus: resolution.resource_status,
                        }
                    }

                    // Resource is valid - use the resolved URL
                    const targetUrl = resolution.redirect_url || buildNotificationUrl(notification)
                    
                    // Show warning if resource has a status message (e.g., expired but viewable)
                    if (resolution.message) {
                        showToast(resolution.message, 'info')
                    }
                    
                    navigate(targetUrl)
                    
                    setIsNavigating(false)
                    onNavigationComplete?.(true, notification)
                    
                    return {
                        success: true,
                        url: targetUrl,
                        resourceStatus: resolution.resource_status,
                    }
                } catch (error) {
                    // Validation request failed - fall back to built URL
                    console.warn('Failed to validate notification target:', error)
                    
                    // Use the notification's link if available, otherwise build from action config
                    const url = notification.link || buildNotificationUrl(notification)
                    navigate(url)
                    
                    setIsNavigating(false)
                    onNavigationComplete?.(true, notification)
                    
                    return {
                        success: true,
                        url,
                    }
                }
            } else {
                // No validation needed - navigate directly
                const url = buildNotificationUrl(notification)
                navigate(url)
                
                setIsNavigating(false)
                onNavigationComplete?.(true, notification)
                
                return {
                    success: true,
                    url,
                }
            }
        } catch (error) {
            console.error('Navigation failed:', error)
            const errorMessage = 'Failed to navigate. Please try again.'
            setNavigationError(errorMessage)
            showToast(errorMessage, 'error')
            
            setIsNavigating(false)
            onNavigationComplete?.(false, notification)
            
            return {
                success: false,
                url: getFallbackUrl(notification),
                message: errorMessage,
            }
        }
    }, [navigate, markAsRead, onNavigationStart, onNavigationComplete, showToast])

    /**
     * Get the predicted URL for a notification (without navigation)
     */
    const getNotificationUrl = useCallback((notification: Notification): string => {
        return buildNotificationUrl(notification)
    }, [])

    /**
     * Check if a notification has a valid action target
     */
    const hasValidAction = useCallback((notification: Notification): boolean => {
        const url = buildNotificationUrl(notification)
        return url !== '/notifications' && url !== ''
    }, [])

    return {
        /** Navigate to a notification's target */
        navigateToNotification,
        /** Get the URL for a notification without navigating */
        getNotificationUrl,
        /** Check if notification has a valid action */
        hasValidAction,
        /** Whether navigation is in progress */
        isNavigating,
        /** Current navigation error, if any */
        navigationError,
        /** Clear the navigation error */
        clearError: () => setNavigationError(null),
    }
}

export default useNotificationNavigation
