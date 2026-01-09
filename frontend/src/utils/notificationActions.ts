/**
 * Notification action configuration and utilities.
 * 
 * This module provides a centralized mapping between notification types
 * and their corresponding navigation actions, with support for graceful
 * error handling and fallback routes.
 */

import type { Notification, NotificationType } from '@/types'

/**
 * Helper to safely extract numeric ID from metadata
 */
function getMetadataId(metadata: Record<string, unknown>, key: string): number | undefined {
    const value = metadata?.[key]
    if (typeof value === 'number') return value
    if (typeof value === 'string') {
        const parsed = parseInt(value, 10)
        return isNaN(parsed) ? undefined : parsed
    }
    return undefined
}

/**
 * Action configuration for a notification type
 */
export interface NotificationAction {
    /** Primary route to navigate to (supports :param placeholders) */
    route: string
    /** Fallback route if primary navigation fails */
    fallbackRoute: string
    /** Parameters extracted from notification data */
    getParams: (notification: Notification) => Record<string, string | number | undefined>
    /** Human-readable description of the action */
    description: string
    /** Whether to verify the resource exists before navigation */
    requiresValidation: boolean
    /** Resource type for validation (match, job, profile, etc.) */
    resourceType?: 'match' | 'job' | 'profile' | 'message' | 'settings'
    /** Use query param instead of path param for highlighting */
    useQueryParam?: boolean
}

/**
 * Comprehensive mapping of notification types to their actions.
 * Each notification type has a defined navigation behavior.
 */
export const NOTIFICATION_ACTIONS: Record<NotificationType, NotificationAction> = {
    // Match-related notifications
    match_found: {
        route: '/developer/matches',
        fallbackRoute: '/developer/matches',
        getParams: (n) => ({ highlight: n.related_match ?? getMetadataId(n.metadata, 'match_id') }),
        description: 'View job match details',
        requiresValidation: true,
        resourceType: 'match',
        useQueryParam: true,
    },
    match_summary: {
        route: '/developer/matches',
        fallbackRoute: '/developer/matches',
        getParams: () => ({}),
        description: 'View all matches',
        requiresValidation: false,
    },
    match_updated: {
        route: '/developer/matches',
        fallbackRoute: '/developer/matches',
        getParams: (n) => ({ highlight: n.related_match ?? getMetadataId(n.metadata, 'match_id') }),
        description: 'View updated match',
        requiresValidation: true,
        resourceType: 'match',
        useQueryParam: true,
    },

    // Profile-related notifications
    profile_viewed: {
        route: '/developer/insights',
        fallbackRoute: '/developer/profile',
        getParams: () => ({}),
        description: 'View profile insights',
        requiresValidation: false,
    },
    analysis_complete: {
        route: '/developer/profile',
        fallbackRoute: '/developer/profile',
        getParams: () => ({}),
        description: 'View profile analysis results',
        requiresValidation: false,
    },
    analysis_started: {
        route: '/developer/profile',
        fallbackRoute: '/developer/profile',
        getParams: () => ({}),
        description: 'View profile analysis status',
        requiresValidation: false,
    },

    // Communication notifications
    contacted: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View company message',
        requiresValidation: true,
        resourceType: 'message',
    },
    message_received: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'Read message',
        requiresValidation: true,
        resourceType: 'message',
    },
    developer_interested: {
        route: '/company/conversations/:conversationId',
        fallbackRoute: '/company/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View interested developer',
        requiresValidation: true,
        resourceType: 'message',
    },
    developer_responded: {
        route: '/company/conversations/:conversationId',
        fallbackRoute: '/company/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View developer response',
        requiresValidation: true,
        resourceType: 'message',
    },

    // Conversation workflow notifications
    conversation_shortlist: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View shortlist notification',
        requiresValidation: true,
        resourceType: 'message',
    },
    conversation_interest: {
        route: '/company/conversations/:conversationId',
        fallbackRoute: '/company/conversations?tab=interested',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'Review interested developer',
        requiresValidation: true,
        resourceType: 'message',
    },
    conversation_accepted: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View accepted conversation',
        requiresValidation: true,
        resourceType: 'message',
    },
    conversation_rejected: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'Interest was declined',
        requiresValidation: true,
        resourceType: 'message',
    },
    conversation_message: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'Read conversation message',
        requiresValidation: true,
        resourceType: 'message',
    },
    conversation_phase_changed: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View hiring phase update',
        requiresValidation: true,
        resourceType: 'message',
    },
    conversation_hired: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View hiring confirmation',
        requiresValidation: true,
        resourceType: 'message',
    },

    // Job-related notifications
    job_posted: {
        route: '/company/jobs/:jobId',
        fallbackRoute: '/company/jobs',
        getParams: (n) => ({ jobId: n.related_job ?? getMetadataId(n.metadata, 'job_id') }),
        description: 'View posted job',
        requiresValidation: true,
        resourceType: 'job',
    },
    job_updated: {
        route: '/company/jobs/:jobId',
        fallbackRoute: '/company/jobs',
        getParams: (n) => ({ jobId: n.related_job ?? getMetadataId(n.metadata, 'job_id') }),
        description: 'View job updates',
        requiresValidation: true,
        resourceType: 'job',
    },
    job_closed: {
        route: '/company/jobs/:jobId',
        fallbackRoute: '/company/jobs',
        getParams: (n) => ({ jobId: n.related_job ?? getMetadataId(n.metadata, 'job_id') }),
        description: 'View closed job',
        requiresValidation: false, // Job might still be viewable when closed
        resourceType: 'job',
    },
    application_received: {
        route: '/company/jobs/:jobId/matches',
        fallbackRoute: '/company/jobs',
        getParams: (n) => ({ jobId: n.related_job ?? getMetadataId(n.metadata, 'job_id') }),
        description: 'View applications',
        requiresValidation: true,
        resourceType: 'job',
    },
    application_status: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View application status',
        requiresValidation: true,
        resourceType: 'message',
    },

    // Interview/Offer notifications
    interview_scheduled: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View interview details',
        requiresValidation: true,
        resourceType: 'message',
    },
    interview_reminder: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View interview reminder',
        requiresValidation: true,
        resourceType: 'message',
    },
    offer_extended: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View job offer',
        requiresValidation: true,
        resourceType: 'message',
    },
    offer_accepted: {
        route: '/developer/conversations/:conversationId',
        fallbackRoute: '/developer/conversations',
        getParams: (n) => ({
            conversationId: getMetadataId(n.metadata, 'conversation_id'),
        }),
        description: 'View hiring confirmation',
        requiresValidation: true,
        resourceType: 'message',
    },
    offer_declined: {
        route: '/company/jobs/:jobId/matches',
        fallbackRoute: '/company/jobs',
        getParams: (n) => ({
            jobId: n.related_job ?? getMetadataId(n.metadata, 'job_id'),
            highlight: n.related_match ?? getMetadataId(n.metadata, 'match_id'),
        }),
        description: 'View declined offer',
        requiresValidation: true,
        resourceType: 'match',
        useQueryParam: true,
    },

    // System notifications
    system_announcement: {
        route: '/notifications',
        fallbackRoute: '/',
        getParams: () => ({}),
        description: 'View announcement',
        requiresValidation: false,
    },
    account_update: {
        route: '/developer/settings',
        fallbackRoute: '/',
        getParams: () => ({}),
        description: 'View account settings',
        requiresValidation: false,
        resourceType: 'settings',
    },
}

/**
 * Build the actual navigation URL for a notification.
 * Replaces :param placeholders with actual values and adds query params.
 */
export function buildNotificationUrl(notification: Notification): string {
    const action = NOTIFICATION_ACTIONS[notification.notification_type]
    
    if (!action) {
        // Unknown notification type - use link from notification or fallback
        return notification.link || '/notifications'
    }

    const params = action.getParams(notification)
    let url = action.route
    const queryParams: string[] = []

    // Process all params
    for (const [key, value] of Object.entries(params)) {
        if (value !== undefined && value !== null) {
            // If this is a query param (like 'highlight' or 'tab'), add to query string
            if ((key === 'highlight' || key === 'tab') && action.useQueryParam) {
                queryParams.push(`${key}=${String(value)}`)
            } else {
                // Replace path placeholder
                url = url.replace(`:${key}`, String(value))
            }
        }
    }

    // If any path placeholder remains, use fallback
    if (url.includes(':')) {
        // Check if notification has a direct link
        if (notification.link) {
            return notification.link
        }
        return action.fallbackRoute
    }

    // Append query params
    if (queryParams.length > 0) {
        url += `?${queryParams.join('&')}`
    }

    return url
}

/**
 * Get the action configuration for a notification type
 */
export function getNotificationAction(type: NotificationType): NotificationAction | undefined {
    return NOTIFICATION_ACTIONS[type]
}

/**
 * Check if a notification requires resource validation before navigation
 */
export function requiresValidation(notification: Notification): boolean {
    const action = NOTIFICATION_ACTIONS[notification.notification_type]
    return action?.requiresValidation ?? false
}

/**
 * Get the fallback URL for a notification if navigation fails
 */
export function getFallbackUrl(notification: Notification): string {
    const action = NOTIFICATION_ACTIONS[notification.notification_type]
    return action?.fallbackRoute ?? '/notifications'
}

/**
 * Get the resource type that needs validation for a notification
 */
export function getResourceType(notification: Notification): string | undefined {
    const action = NOTIFICATION_ACTIONS[notification.notification_type]
    return action?.resourceType
}

/**
 * Parse URL parameters for router navigation
 */
export function getNavigationParams(notification: Notification): Record<string, string> {
    const action = NOTIFICATION_ACTIONS[notification.notification_type]
    if (!action) return {}

    const params = action.getParams(notification)
    const result: Record<string, string> = {}

    for (const [key, value] of Object.entries(params)) {
        if (value !== undefined && value !== null) {
            result[key] = String(value)
        }
    }

    return result
}
