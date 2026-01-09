/**
 * Notification type definitions for the RepoRecruit platform.
 */

// Notification types matching backend TYPE_CHOICES
export type NotificationType =
    // Match-related
    | 'match_found'
    | 'match_summary'
    | 'match_updated'
    // Profile-related
    | 'profile_viewed'
    | 'analysis_complete'
    | 'analysis_started'
    // Communication
    | 'contacted'
    | 'message_received'
    | 'developer_interested'
    | 'developer_responded'
    // Conversation workflow
    | 'conversation_shortlist'
    | 'conversation_interest'
    | 'conversation_accepted'
    | 'conversation_rejected'
    | 'conversation_message'
    | 'conversation_phase_changed'
    | 'conversation_hired'
    // Job-related
    | 'job_posted'
    | 'job_updated'
    | 'job_closed'
    | 'application_received'
    | 'application_status'
    // Interview/Offer
    | 'interview_scheduled'
    | 'interview_reminder'
    | 'offer_extended'
    | 'offer_accepted'
    | 'offer_declined'
    // System
    | 'system_announcement'
    | 'account_update'

export type NotificationPriority = 'low' | 'normal' | 'high' | 'urgent'

export type NotificationChannel = 'in_app' | 'email' | 'push' | 'all'

export type EmailFrequency = 'immediate' | 'daily' | 'weekly' | 'never'

export interface Notification {
    id: number
    notification_type: NotificationType
    title: string
    body: string
    link: string
    priority: NotificationPriority
    channel: NotificationChannel
    metadata: Record<string, unknown>
    related_match: number | null
    related_job: number | null
    related_conversation: number | null
    job_title: string | null
    company_name: string | null
    match_score: number | null
    is_read: boolean
    is_archived: boolean
    created_at: string
    read_at: string | null
}

export interface NotificationListItem {
    id: number
    notification_type: NotificationType
    title: string
    link: string
    priority: NotificationPriority
    is_read: boolean
    created_at: string
}

export interface NotificationUnreadCount {
    count: number
    high_priority_count: number
    by_type: Record<NotificationType, number>
}

export interface NotificationStats {
    total: number
    unread: number
    this_week: number
    this_month: number
    by_type: Record<NotificationType, { label: string; count: number }>
    by_priority: Record<NotificationPriority, { label: string; count: number }>
}

export interface NotificationPreferences {
    email_new_match: boolean
    email_profile_viewed: boolean
    email_company_contact: boolean
    email_match_summary: boolean
    email_frequency: EmailFrequency
    push_enabled: boolean
}

export interface DeviceToken {
    id: number
    platform: 'web' | 'ios' | 'android'
    token: string
    device_name: string
    device_id: string
    is_active: boolean
    last_used_at: string | null
    created_at: string
}

// WebSocket message types
export interface WSConnectionMessage {
    type: 'connection_established'
    user_id: number
    unread_count: number
    timestamp: string
}

export interface WSNewNotificationMessage {
    type: 'new_notification'
    notification: Notification
    timestamp: string
}

export interface WSUnreadCountMessage {
    type: 'unread_count'
    count: number
}

export interface WSMarkedReadMessage {
    type: 'marked_read'
    count: number
    unread_count: number
}

export interface WSPongMessage {
    type: 'pong'
    timestamp: string
}

export interface WSErrorMessage {
    type: 'error'
    message: string
}

export type WSIncomingMessage =
    | WSConnectionMessage
    | WSNewNotificationMessage
    | WSUnreadCountMessage
    | WSMarkedReadMessage
    | WSPongMessage
    | WSErrorMessage

// Client message types
export interface WSPingMessage {
    type: 'ping'
}

export interface WSMarkReadMessage {
    type: 'mark_read'
    notification_ids?: number[]
    mark_all?: boolean
}

export interface WSGetUnreadCountMessage {
    type: 'get_unread_count'
}

export interface WSGetRecentMessage {
    type: 'get_recent'
    limit?: number
}

export type WSOutgoingMessage =
    | WSPingMessage
    | WSMarkReadMessage
    | WSGetUnreadCountMessage
    | WSGetRecentMessage

// Notification type display helpers
export const NOTIFICATION_TYPE_LABELS: Record<NotificationType, string> = {
    match_found: 'New Match',
    match_summary: 'Match Summary',
    match_updated: 'Match Updated',
    profile_viewed: 'Profile Viewed',
    analysis_complete: 'Analysis Complete',
    analysis_started: 'Analysis Started',
    contacted: 'Company Contact',
    message_received: 'New Message',
    developer_interested: 'Developer Interested',
    developer_responded: 'Developer Response',
    conversation_shortlist: 'Shortlisted',
    conversation_interest: 'Interest Expressed',
    conversation_accepted: 'Interest Accepted',
    conversation_rejected: 'Interest Declined',
    conversation_message: 'New Conversation Message',
    conversation_phase_changed: 'Hiring Phase Updated',
    conversation_hired: 'Hired!',
    job_posted: 'New Job',
    job_updated: 'Job Updated',
    job_closed: 'Job Closed',
    application_received: 'Application Received',
    application_status: 'Application Status',
    interview_scheduled: 'Interview Scheduled',
    interview_reminder: 'Interview Reminder',
    offer_extended: 'Offer Extended',
    offer_accepted: 'Offer Accepted',
    offer_declined: 'Offer Declined',
    system_announcement: 'Announcement',
    account_update: 'Account Update',
}

export const NOTIFICATION_TYPE_ICONS: Record<NotificationType, string> = {
    match_found: '🎯',
    match_summary: '📊',
    match_updated: '🔄',
    profile_viewed: '👀',
    analysis_complete: '✅',
    analysis_started: '⏳',
    contacted: '💬',
    message_received: '✉️',
    developer_interested: '⭐',
    developer_responded: '💬',
    conversation_shortlist: '⭐',
    conversation_interest: '🙋',
    conversation_accepted: '✅',
    conversation_rejected: '❌',
    conversation_message: '💬',
    conversation_phase_changed: '📊',
    conversation_hired: '🎉',
    job_posted: '📢',
    job_updated: '📝',
    job_closed: '🔒',
    application_received: '📥',
    application_status: '📋',
    interview_scheduled: '📅',
    interview_reminder: '⏰',
    offer_extended: '🎉',
    offer_accepted: '✅',
    offer_declined: '❌',
    system_announcement: '📣',
    account_update: '👤',
}

export const PRIORITY_COLORS: Record<NotificationPriority, string> = {
    low: 'gray',
    normal: 'blue',
    high: 'orange',
    urgent: 'red',
}
