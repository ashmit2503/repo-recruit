/**
 * Hiring Conversation Types for RepoRecruit
 * 
 * This module defines types for the workflow-driven hiring communication system.
 * All communication is tied to hiring intent, candidate evaluation, and job pipelines.
 */

import { JobListItem } from './job'
import { DeveloperPublic } from './developer'
import { CompanyPublic } from './company'

// ============================================
// CONVERSATION STATES
// ============================================

/**
 * Conversation workflow states.
 * 
 * State Flow:
 * 
 * Company-initiated (Flow A):
 *   PENDING_SHORTLIST -> Company shortlists -> ACTIVE
 * 
 * Developer-initiated (Flow B):
 *   PENDING_INTEREST -> Developer expresses interest -> PENDING_ACCEPTANCE
 *   PENDING_ACCEPTANCE -> Company accepts -> ACTIVE
 *   PENDING_ACCEPTANCE -> Company rejects -> REJECTED
 * 
 * Terminal States:
 *   ACTIVE -> HIRED (position filled)
 *   ACTIVE -> CLOSED (withdrawn, etc.)
 *   Any -> ARCHIVED (record keeping)
 */
export type ConversationState =
    | 'pending_shortlist'      // Match exists, no communication yet
    | 'pending_interest'       // Developer viewing job, hasn't expressed interest
    | 'pending_acceptance'     // Developer expressed interest, waiting company decision
    | 'active'                 // Two-way communication is open
    | 'rejected'               // Company rejected developer's interest
    | 'hired'                  // Developer was hired for this position
    | 'closed'                 // Conversation closed
    | 'archived'               // Archived for record-keeping

/**
 * Who initiated the conversation
 */
export type InitiationType = 'company' | 'developer'

/**
 * Hiring phase tracking
 */
export type HiringPhase =
    | 'initial'       // Initial Contact
    | 'screening'     // Screening
    | 'technical'     // Technical Interview
    | 'final'         // Final Interview
    | 'offer'         // Offer Stage
    | 'negotiation'   // Negotiation
    | 'completed'     // Completed

// ============================================
// MESSAGE TYPES
// ============================================

export type ConversationMessageType =
    // Regular messages
    | 'initial_contact'
    | 'reply'
    | 'general'
    // Interview-related
    | 'interview_request'
    | 'interview_details'
    | 'interview_feedback'
    // Offer-related
    | 'offer'
    | 'offer_response'
    | 'offer_negotiation'
    // System messages
    | 'shortlisted'
    | 'interest_accepted'
    | 'interest_rejected'
    | 'phase_changed'
    | 'hired'
    | 'closed'
    | 'system'

export type MessageSenderType = 'company' | 'developer' | 'system'

/**
 * A message within a hiring conversation
 */
export interface ConversationMessage {
    id: number
    sender_type: MessageSenderType
    sender_name: string
    message_type: ConversationMessageType
    subject: string
    body: string
    metadata: Record<string, unknown>
    is_read: boolean
    read_at: string | null
    is_system_message: boolean
    created_at: string
}

/**
 * Payload for creating a new message
 */
export interface ConversationMessageCreate {
    subject?: string
    body: string
    message_type?: ConversationMessageType
    metadata?: Record<string, unknown>
}

// ============================================
// EVENT TYPES
// ============================================

export type ConversationEventType =
    // State transitions
    | 'state_changed'
    | 'phase_changed'
    // Communication events
    | 'message_sent'
    | 'message_read'
    | 'messages_marked_read'
    // Interest/shortlist events
    | 'interest_expressed'
    | 'interest_accepted'
    | 'interest_rejected'
    | 'shortlisted'
    // Hiring events
    | 'interview_scheduled'
    | 'offer_extended'
    | 'offer_accepted'
    | 'offer_declined'
    | 'hired'
    // Admin events
    | 'conversation_closed'
    | 'conversation_archived'
    | 'note_added'

export type EventActorType = 'company' | 'developer' | 'system'

/**
 * Audit event for conversation timeline
 */
export interface ConversationEvent {
    id: number
    event_type: ConversationEventType
    event_label: string
    actor_type: EventActorType
    metadata: Record<string, unknown>
    created_at: string
}

// ============================================
// CONVERSATION TYPES
// ============================================

/**
 * Last message preview for lists
 */
export interface LastMessagePreview {
    body: string
    sender_type: MessageSenderType
    created_at: string
}

/**
 * Compact conversation for list views
 */
export interface ConversationListItem {
    id: number
    // Job info
    job_id: number
    job_title: string
    job_slug: string
    // Company info
    company_name: string
    company_logo: string | null
    // Developer info
    developer_id: number
    developer_name: string
    developer_avatar: string | null
    // State info
    state: ConversationState
    state_label: string
    initiation_type: InitiationType
    hiring_phase: HiringPhase
    // Message stats
    message_count: number
    developer_unread_count: number
    company_unread_count: number
    last_message_at: string | null
    last_message_by: MessageSenderType | null
    last_message_preview: LastMessagePreview | null
    // Permissions
    can_message: boolean
    // Timestamps
    created_at: string
}

/**
 * Full conversation details
 */
export interface Conversation {
    id: number
    // Full related objects
    job: JobListItem
    company: CompanyPublic
    developer: DeveloperPublic
    // Match info if available
    match_score: number | null
    matching_skills: string[]
    // State info
    state: ConversationState
    state_label: string
    initiation_type: InitiationType
    hiring_phase: HiringPhase
    hiring_phase_label: string
    // Message stats
    message_count: number
    developer_unread_count: number
    company_unread_count: number
    unread_count: number  // For current user
    last_message_at: string | null
    last_message_by: MessageSenderType | null
    // Permissions
    can_message: boolean
    can_company_act: boolean
    can_developer_act: boolean
    // Timestamps
    communication_opened_at: string | null
    interest_expressed_at: string | null
    shortlisted_at: string | null
    closed_at: string | null
    close_reason: string
    created_at: string
    updated_at: string
}

/**
 * Conversation with all messages included
 */
export interface ConversationWithMessages extends Conversation {
    messages: ConversationMessage[]
    recent_events: ConversationEvent[]
}

// ============================================
// API REQUEST/RESPONSE TYPES
// ============================================

export interface ConversationListParams {
    state?: ConversationState
    job_id?: number
    unread_only?: boolean
    include_closed?: boolean
    pending_interest?: boolean
    page?: number
    page_size?: number
}

export interface PaginatedConversationList {
    count: number
    next: string | null
    previous: string | null
    results: ConversationListItem[]
}

export interface MessagesResponse {
    messages: ConversationMessage[]
    can_send_message: boolean
    message_count: number
    state: ConversationState
}

export interface TimelineResponse {
    events: ConversationEvent[]
    state: ConversationState
    hiring_phase: HiringPhase
    message_count: number
}

export interface ExpressInterestRequest {
    job_id: number
    message?: string
}

export interface ExpressInterestResponse {
    status: string
    conversation_id: number
    state: ConversationState
    message: string
}

export interface AcceptInterestRequest {
    intro_message?: string
}

export interface RejectInterestRequest {
    reason?: string
}

export interface ShortlistDeveloperRequest {
    job_id: number
    developer_id: number
    intro_message?: string
}

export interface UpdatePhaseRequest {
    phase: HiringPhase
    notify?: boolean
}

export interface CloseConversationRequest {
    reason?: string
}

export interface ConversationActionResponse {
    status: string
    conversation_id?: number
    message?: string
    state?: ConversationState
    reason?: string
    old_phase?: HiringPhase
    new_phase?: HiringPhase
    count?: number
}

export interface SendMessageResponse {
    message: ConversationMessage
    status: string
}

export interface UnreadCountResponse {
    conversations_with_unread: number
    total_unread_messages: number
    pending_interest_count?: number  // Company only
}

// ============================================
// UI STATE TYPES
// ============================================

/**
 * State labels for display
 */
export const CONVERSATION_STATE_LABELS: Record<ConversationState, string> = {
    pending_shortlist: 'Pending - No Communication',
    pending_interest: 'Pending - Developer Viewing',
    pending_acceptance: 'Pending - Awaiting Company Decision',
    active: 'Active - Communication Open',
    rejected: 'Rejected',
    hired: 'Hired',
    closed: 'Closed',
    archived: 'Archived',
}

/**
 * Hiring phase labels for display
 */
export const HIRING_PHASE_LABELS: Record<HiringPhase, string> = {
    initial: 'Initial Contact',
    screening: 'Screening',
    technical: 'Technical Interview',
    final: 'Final Interview',
    offer: 'Offer Stage',
    negotiation: 'Negotiation',
    completed: 'Completed',
}

/**
 * State colors for badges
 */
export const CONVERSATION_STATE_COLORS: Record<ConversationState, 'default' | 'primary' | 'success' | 'warning' | 'danger'> = {
    pending_shortlist: 'default',
    pending_interest: 'default',
    pending_acceptance: 'warning',
    active: 'success',
    rejected: 'danger',
    hired: 'success',
    closed: 'default',
    archived: 'default',
}

/**
 * Check if conversation state is terminal
 */
export function isTerminalState(state: ConversationState): boolean {
    return ['rejected', 'hired', 'closed', 'archived'].includes(state)
}

/**
 * Check if messaging is possible in this state
 */
export function canMessageInState(state: ConversationState): boolean {
    return state === 'active'
}

/**
 * Get appropriate action label for company based on state
 */
export function getCompanyActionLabel(state: ConversationState): string | null {
    switch (state) {
        case 'pending_shortlist':
            return 'Shortlist'
        case 'pending_acceptance':
            return 'Accept Interest'
        case 'active':
            return 'Send Message'
        default:
            return null
    }
}

/**
 * Get appropriate action label for developer based on state
 */
export function getDeveloperActionLabel(state: ConversationState): string | null {
    switch (state) {
        case 'pending_shortlist':
        case 'pending_interest':
            return 'Express Interest'
        case 'active':
            return 'Send Message'
        default:
            return null
    }
}
