import { JobListItem, Job } from './job'
import { DeveloperPublic } from './developer'
import { RepositoryListItem } from './repository'

export type MatchStatus = 'pending' | 'viewed' | 'interested' | 'not_interested' | 'contacted' | 'interviewing' | 'offered' | 'hired' | 'declined'
export type DeveloperMatchStatus = 'pending' | 'interested' | 'not_interested' | 'applied'
export type CompanyMatchStatus = 'pending' | 'shortlisted' | 'contacted' | 'interviewing' | 'offered' | 'rejected' | 'hired' | 'accepted'
export type MessageType = 'initial_contact' | 'reply' | 'interview_request' | 'interview_details' | 'offer' | 'offer_response' | 'general' | 'system'
export type SenderType = 'company' | 'developer'
export type CommunicationEventType = 
    | 'communication_opened' | 'message_sent' | 'message_read' | 'messages_marked_read'
    | 'developer_interested' | 'developer_not_interested' | 'company_shortlisted' 
    | 'company_contacted' | 'interview_scheduled' | 'offer_extended' 
    | 'offer_accepted' | 'offer_declined' | 'company_rejected' | 'hired'

// ============================================
// MATCH MESSAGE TYPES
// ============================================

export interface MatchMessage {
    id: number
    sender_type: SenderType
    sender_name: string
    message_type: MessageType
    subject: string
    body: string
    metadata: Record<string, unknown>
    is_read: boolean
    read_at: string | null
    created_at: string
}

export interface MatchMessageCreate {
    subject?: string
    body: string
    message_type?: MessageType
    metadata?: Record<string, unknown>
}

export interface MatchCommunicationEvent {
    id: number
    event_type: CommunicationEventType
    actor_type: SenderType | 'system'
    metadata: Record<string, unknown>
    created_at: string
}

// ============================================
// MATCH TYPES
// ============================================

export interface Match {
    id: number
    job: JobListItem
    match_score: number
    skill_overlap_score: number
    experience_score: number
    location_score: number
    project_relevance_score: number
    salary_score: number
    matching_skills: string[]
    missing_skills: string[]
    relevant_projects: RepositoryListItem[]
    explanation: string | null
    developer_status: DeveloperMatchStatus
    company_status: CompanyMatchStatus
    status: MatchStatus
    is_high_quality: boolean
    is_mutual_interest: boolean
    created_at: string
    viewed_at: string | null
    contacted_at: string | null
    // Communication state
    is_communication_open: boolean
    can_communicate: boolean
    can_send_message: boolean
    communication_opened_at: string | null
    last_message_at: string | null
    message_count: number
    unread_count: number
}

export interface MatchDetail extends Omit<Match, 'job'> {
    job: Job
    score_breakdown: ScoreBreakdown
}

export interface ScoreBreakdown {
    skills: {
        score: number
        weight: number
        contribution: number
        matching_count: number
        missing_count: number
    }
    experience: {
        score: number
        weight: number
        contribution: number
    }
    location: {
        score: number
        weight: number
        contribution: number
    }
    projects: {
        score: number
        weight: number
        contribution: number
        relevant_count: number
    }
    salary: {
        score: number
        weight: number
        contribution: number
    }
}

export interface MatchCompany {
    id: number
    developer: DeveloperPublic
    job_title: string
    match_score: number
    skill_overlap_score: number
    experience_score: number
    location_score: number
    project_relevance_score: number
    salary_score: number
    matching_skills: string[]
    missing_skills: string[]
    relevant_projects: RepositoryListItem[]
    explanation: string | null
    developer_status: DeveloperMatchStatus
    company_status: CompanyMatchStatus
    status: MatchStatus
    company_notes: string
    is_high_quality: boolean
    is_mutual_interest: boolean
    created_at: string
    developer_responded_at: string | null
    contacted_at: string | null
    interview_scheduled_at: string | null
    // Communication state
    is_communication_open: boolean
    can_communicate: boolean
    can_send_message: boolean
    communication_opened_at: string | null
    last_message_at: string | null
    message_count: number
    unread_count: number
}

export interface MatchListItem {
    id: number
    job_title: string
    company_name: string
    company_logo: string | null
    location: string
    remote_option: string
    salary_range_display: string | null
    experience_level: string
    match_score: number
    matching_skills: string[]
    missing_skills: string[]
    developer_status: DeveloperMatchStatus
    company_status: CompanyMatchStatus
    status: MatchStatus
    is_high_quality: boolean
    created_at: string
    viewed_at: string | null
    // Communication state
    has_messages: boolean
    unread_count: number
    last_message_at: string | null
}

export interface MatchFilters {
    min_score?: number
    max_score?: number
    status?: MatchStatus
    developer_status?: DeveloperMatchStatus
    company_status?: CompanyMatchStatus
    high_quality?: boolean
    has_explanation?: boolean
    interested_only?: boolean
    ordering?: string
}

export interface MatchStats {
    total_matches: number
    pending: number
    interested: number
    not_interested?: number
    contacted: number
    interviewing?: number
    average_score: number
    average_skill_score?: number
    average_experience_score?: number
    high_quality_matches: number
    new_this_week: number
    mutual_interest?: number
}

export interface CompanyMatchStats extends MatchStats {
    shortlisted: number
    hired: number
    interested_developers: number
    response_rate: number
}

/**
 * @deprecated Use MatchMessage instead
 */
export interface ContactMessage {
    id: number
    subject: string
    body: string
    is_read: boolean
    read_at: string | null
    created_at: string
}

export interface MatchMessagesResponse {
    messages: MatchMessage[]
    can_send_message: boolean
    message_count: number
}

export interface MatchCommunicationHistoryResponse {
    events: MatchCommunicationEvent[]
    communication_opened_at: string | null
    message_count: number
}

export interface MatchRecommendation {
    type: 'action' | 'skill' | 'info'
    priority: 'high' | 'medium' | 'low'
    message: string
    action?: string
    skills?: string[]
}
