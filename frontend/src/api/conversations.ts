/**
 * Hiring Conversations API Module
 * 
 * Provides API methods for the workflow-driven hiring communication system.
 * All communication is tied to hiring intent, candidate evaluation, and job pipelines.
 */

import api from './client'
import type {
    Conversation,
    ConversationWithMessages,
    ConversationListItem,
    ConversationListParams,
    PaginatedConversationList,
    ConversationMessage,
    ConversationMessageCreate,
    MessagesResponse,
    TimelineResponse,
    ExpressInterestRequest,
    ExpressInterestResponse,
    AcceptInterestRequest,
    RejectInterestRequest,
    ShortlistDeveloperRequest,
    UpdatePhaseRequest,
    CloseConversationRequest,
    ConversationActionResponse,
    SendMessageResponse,
    UnreadCountResponse,
} from '@/types/conversation'

export const conversationsApi = {
    // ============================================
    // DEVELOPER ENDPOINTS
    // ============================================

    /**
     * Get developer's conversations list
     */
    getDeveloperConversations: async (params?: ConversationListParams): Promise<PaginatedConversationList> => {
        const response = await api.get<PaginatedConversationList>('/conversations/developer/', { params })
        return response.data
    },

    /**
     * Get single conversation detail (for developer)
     */
    getDeveloperConversation: async (id: number): Promise<ConversationWithMessages> => {
        const response = await api.get<ConversationWithMessages>(`/conversations/developer/${id}/`)
        return response.data
    },

    /**
     * Get all messages in a conversation (for developer)
     */
    getDeveloperMessages: async (conversationId: number): Promise<MessagesResponse> => {
        const response = await api.get<MessagesResponse>(`/conversations/developer/${conversationId}/messages/`)
        return response.data
    },

    /**
     * Send message in a conversation (as developer)
     */
    sendDeveloperMessage: async (
        conversationId: number, 
        message: ConversationMessageCreate
    ): Promise<SendMessageResponse> => {
        const response = await api.post<SendMessageResponse>(
            `/conversations/developer/${conversationId}/send_message/`,
            message
        )
        return response.data
    },

    /**
     * Mark all messages as read (as developer)
     */
    markDeveloperMessagesRead: async (conversationId: number): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/developer/${conversationId}/mark_read/`
        )
        return response.data
    },

    /**
     * Get conversation timeline/events (as developer)
     */
    getDeveloperTimeline: async (conversationId: number): Promise<TimelineResponse> => {
        const response = await api.get<TimelineResponse>(
            `/conversations/developer/${conversationId}/timeline/`
        )
        return response.data
    },

    /**
     * Express interest in a job (Flow B initiation)
     */
    expressInterest: async (request: ExpressInterestRequest): Promise<ExpressInterestResponse> => {
        const response = await api.post<ExpressInterestResponse>(
            '/conversations/developer/express_interest/',
            request
        )
        return response.data
    },

    /**
     * Get developer's unread count
     */
    getDeveloperUnreadCount: async (): Promise<UnreadCountResponse> => {
        const response = await api.get<UnreadCountResponse>('/conversations/developer/unread_count/')
        return response.data
    },

    // ============================================
    // COMPANY ENDPOINTS
    // ============================================

    /**
     * Get company's conversations list
     */
    getCompanyConversations: async (params?: ConversationListParams): Promise<PaginatedConversationList> => {
        const response = await api.get<PaginatedConversationList>('/conversations/company/', { params })
        return response.data
    },

    /**
     * Get single conversation detail (for company)
     */
    getCompanyConversation: async (id: number): Promise<ConversationWithMessages> => {
        const response = await api.get<ConversationWithMessages>(`/conversations/company/${id}/`)
        return response.data
    },

    /**
     * Get all messages in a conversation (for company)
     */
    getCompanyMessages: async (conversationId: number): Promise<MessagesResponse> => {
        const response = await api.get<MessagesResponse>(`/conversations/company/${conversationId}/messages/`)
        return response.data
    },

    /**
     * Send message in a conversation (as company)
     */
    sendCompanyMessage: async (
        conversationId: number, 
        message: ConversationMessageCreate
    ): Promise<SendMessageResponse> => {
        const response = await api.post<SendMessageResponse>(
            `/conversations/company/${conversationId}/send_message/`,
            message
        )
        return response.data
    },

    /**
     * Mark all messages as read (as company)
     */
    markCompanyMessagesRead: async (conversationId: number): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/company/${conversationId}/mark_read/`
        )
        return response.data
    },

    /**
     * Accept developer's interest (Flow B acceptance)
     */
    acceptInterest: async (
        conversationId: number, 
        request?: AcceptInterestRequest
    ): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/company/${conversationId}/accept_interest/`,
            request || {}
        )
        return response.data
    },

    /**
     * Reject developer's interest (Flow B rejection)
     */
    rejectInterest: async (
        conversationId: number, 
        request?: RejectInterestRequest
    ): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/company/${conversationId}/reject_interest/`,
            request || {}
        )
        return response.data
    },

    /**
     * Update hiring phase of a conversation
     */
    updatePhase: async (
        conversationId: number, 
        request: UpdatePhaseRequest
    ): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/company/${conversationId}/update_phase/`,
            request
        )
        return response.data
    },

    /**
     * Close a conversation
     */
    closeConversation: async (
        conversationId: number, 
        request?: CloseConversationRequest
    ): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/company/${conversationId}/close/`,
            request || {}
        )
        return response.data
    },

    /**
     * Mark candidate as hired
     */
    markHired: async (conversationId: number): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            `/conversations/company/${conversationId}/hire/`
        )
        return response.data
    },

    /**
     * Shortlist a developer for a job (Flow A initiation)
     */
    shortlistDeveloper: async (request: ShortlistDeveloperRequest): Promise<ConversationActionResponse> => {
        const response = await api.post<ConversationActionResponse>(
            '/conversations/company/shortlist_developer/',
            request
        )
        return response.data
    },

    /**
     * Get list of developers who expressed interest (pending acceptance)
     */
    getInterestedDevelopers: async (jobId?: number): Promise<PaginatedConversationList> => {
        const params = jobId ? { job_id: jobId } : undefined
        const response = await api.get<PaginatedConversationList>(
            '/conversations/company/interested/',
            { params }
        )
        return response.data
    },

    /**
     * Get company's unread count
     */
    getCompanyUnreadCount: async (): Promise<UnreadCountResponse> => {
        const response = await api.get<UnreadCountResponse>('/conversations/company/unread_count/')
        return response.data
    },
}

export default conversationsApi
