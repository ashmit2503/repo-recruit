/**
 * Notifications API module for RepoRecruit platform.
 */

import api from './client'
import type {
    Notification,
    NotificationListItem,
    NotificationUnreadCount,
    NotificationStats,
    NotificationPreferences,
    DeviceToken,
} from '@/types'

export interface NotificationListParams {
    page?: number
    type?: string
    is_read?: boolean
    priority?: string
    include_archived?: boolean
}

export interface NotificationListResponse {
    count: number
    next: string | null
    previous: string | null
    results: NotificationListItem[]
}

export interface MarkReadParams {
    notification_ids?: number[]
    mark_all?: boolean
}

// Notification endpoints
export const notificationsApi = {
    /**
     * Get paginated list of notifications
     */
    list: async (params?: NotificationListParams): Promise<NotificationListResponse> => {
        const response = await api.get('/notifications/', { params })
        return response.data
    },

    /**
     * Get a single notification by ID
     */
    get: async (id: number): Promise<Notification> => {
        const response = await api.get(`/notifications/${id}/`)
        return response.data
    },

    /**
     * Get unread notifications (limited)
     */
    getUnread: async (limit: number = 20): Promise<Notification[]> => {
        const response = await api.get('/notifications/unread/', { params: { limit } })
        return response.data
    },

    /**
     * Get unread notification count with breakdown
     */
    getUnreadCount: async (): Promise<NotificationUnreadCount> => {
        const response = await api.get('/notifications/unread_count/')
        return response.data
    },

    /**
     * Get recent notifications since a timestamp (for polling)
     */
    getRecent: async (since?: string): Promise<{ notifications: Notification[]; timestamp: string }> => {
        const response = await api.get('/notifications/recent/', { params: { since } })
        return response.data
    },

    /**
     * Mark a single notification as read
     */
    markRead: async (id: number): Promise<{ status: string }> => {
        const response = await api.post(`/notifications/${id}/mark_read/`)
        return response.data
    },

    /**
     * Mark multiple or all notifications as read
     */
    markAllRead: async (params?: MarkReadParams): Promise<{ marked_read: number }> => {
        const response = await api.post('/notifications/mark_all_read/', params || { mark_all: true })
        return response.data
    },

    /**
     * Archive a notification
     */
    archive: async (id: number): Promise<{ status: string }> => {
        const response = await api.post(`/notifications/${id}/archive/`)
        return response.data
    },

    /**
     * Delete a notification
     */
    dismiss: async (id: number): Promise<void> => {
        await api.delete(`/notifications/${id}/dismiss/`)
    },

    /**
     * Clear all read notifications
     */
    clearAll: async (): Promise<{ deleted: number }> => {
        const response = await api.delete('/notifications/clear_all/')
        return response.data
    },

    /**
     * Get notification statistics
     */
    getStats: async (): Promise<NotificationStats> => {
        const response = await api.get('/notifications/stats/')
        return response.data
    },

    /**
     * Resolve notification target - validates the target resource exists
     * and returns the correct redirect URL
     */
    resolveTarget: async (id: number): Promise<NotificationTargetResolution> => {
        const response = await api.get(`/notifications/${id}/resolve/`)
        return response.data
    },
}

/**
 * Response from notification target resolution
 */
export interface NotificationTargetResolution {
    valid: boolean
    redirect_url: string | null
    fallback_url: string
    resource_status: 'active' | 'deleted' | 'expired' | 'unauthorized' | 'filled' | 'inactive' | 'not_found' | 'unknown'
    message: string | null
    match_id?: number
    job_id?: number
    job_title?: string
    company_name?: string
}

// Device token endpoints (for push notifications)
export const deviceTokensApi = {
    /**
     * Register a device token for push notifications
     */
    register: async (data: {
        platform: 'web' | 'ios' | 'android'
        token: string
        device_name?: string
        device_id?: string
    }): Promise<DeviceToken> => {
        const response = await api.post('/notifications/devices/register/', data)
        return response.data
    },

    /**
     * List user's device tokens
     */
    list: async (): Promise<DeviceToken[]> => {
        const response = await api.get('/notifications/devices/')
        return response.data
    },

    /**
     * Deactivate a device token
     */
    deactivate: async (id: number): Promise<{ status: string }> => {
        const response = await api.post(`/notifications/devices/${id}/deactivate/`)
        return response.data
    },

    /**
     * Delete a device token
     */
    delete: async (id: number): Promise<void> => {
        await api.delete(`/notifications/devices/${id}/`)
    },
}

// Notification preferences (in users API but notification-related)
export const notificationPreferencesApi = {
    /**
     * Get user's notification preferences
     */
    get: async (): Promise<NotificationPreferences> => {
        const response = await api.get('/users/me/notification-preferences/')
        return response.data
    },

    /**
     * Update user's notification preferences
     */
    update: async (data: Partial<NotificationPreferences>): Promise<NotificationPreferences> => {
        const response = await api.patch('/users/me/notification-preferences/', data)
        return response.data
    },
}

export default notificationsApi
