/**
 * React hooks for Hiring Conversations
 * 
 * Provides data fetching and mutation hooks for the workflow-driven
 * hiring communication system.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { conversationsApi } from '@/api/conversations'
import type {
    ConversationListParams,
    ConversationMessageCreate,
    ExpressInterestRequest,
    AcceptInterestRequest,
    RejectInterestRequest,
    ShortlistDeveloperRequest,
    UpdatePhaseRequest,
    CloseConversationRequest,
} from '@/types/conversation'

// ============================================
// QUERY KEYS
// ============================================

export const conversationKeys = {
    all: ['conversations'] as const,
    // Developer
    developerList: (params?: ConversationListParams) => 
        [...conversationKeys.all, 'developer', 'list', params] as const,
    developerDetail: (id: number) => 
        [...conversationKeys.all, 'developer', 'detail', id] as const,
    developerMessages: (id: number) => 
        [...conversationKeys.all, 'developer', 'messages', id] as const,
    developerTimeline: (id: number) => 
        [...conversationKeys.all, 'developer', 'timeline', id] as const,
    developerUnread: () => 
        [...conversationKeys.all, 'developer', 'unread'] as const,
    // Company
    companyList: (params?: ConversationListParams) => 
        [...conversationKeys.all, 'company', 'list', params] as const,
    companyDetail: (id: number) => 
        [...conversationKeys.all, 'company', 'detail', id] as const,
    companyMessages: (id: number) => 
        [...conversationKeys.all, 'company', 'messages', id] as const,
    companyUnread: () => 
        [...conversationKeys.all, 'company', 'unread'] as const,
    interested: (jobId?: number) => 
        [...conversationKeys.all, 'company', 'interested', jobId] as const,
}

// ============================================
// DEVELOPER HOOKS
// ============================================

/**
 * Fetch developer's conversations list
 */
export function useDeveloperConversations(params?: ConversationListParams) {
    return useQuery({
        queryKey: conversationKeys.developerList(params),
        queryFn: () => conversationsApi.getDeveloperConversations(params),
    })
}

/**
 * Fetch single conversation detail (for developer)
 */
export function useDeveloperConversation(id: number) {
    return useQuery({
        queryKey: conversationKeys.developerDetail(id),
        queryFn: () => conversationsApi.getDeveloperConversation(id),
        enabled: id > 0,
    })
}

/**
 * Fetch conversation messages (for developer)
 */
export function useDeveloperMessages(conversationId: number) {
    return useQuery({
        queryKey: conversationKeys.developerMessages(conversationId),
        queryFn: () => conversationsApi.getDeveloperMessages(conversationId),
        enabled: conversationId > 0,
        refetchInterval: 30000, // Poll every 30 seconds for new messages
    })
}

/**
 * Fetch conversation timeline (for developer)
 */
export function useDeveloperTimeline(conversationId: number) {
    return useQuery({
        queryKey: conversationKeys.developerTimeline(conversationId),
        queryFn: () => conversationsApi.getDeveloperTimeline(conversationId),
        enabled: conversationId > 0,
    })
}

/**
 * Fetch developer's unread count
 */
export function useDeveloperConversationUnread() {
    return useQuery({
        queryKey: conversationKeys.developerUnread(),
        queryFn: () => conversationsApi.getDeveloperUnreadCount(),
        refetchInterval: 60000, // Poll every minute
    })
}

/**
 * Send message in conversation (as developer)
 */
export function useSendDeveloperMessage(conversationId: number) {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (message: ConversationMessageCreate) => 
            conversationsApi.sendDeveloperMessage(conversationId, message),
        onSuccess: () => {
            // Invalidate messages and conversation detail
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.developerMessages(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.developerDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.developerList() 
            })
        },
    })
}

/**
 * Mark messages as read (as developer)
 */
export function useMarkDeveloperMessagesRead() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (conversationId: number) => 
            conversationsApi.markDeveloperMessagesRead(conversationId),
        onSuccess: (_, conversationId) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.developerDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.developerUnread() 
            })
        },
    })
}

/**
 * Express interest in a job (Flow B initiation)
 */
export function useExpressInterest() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (request: ExpressInterestRequest) => 
            conversationsApi.expressInterest(request),
        onSuccess: () => {
            // Invalidate conversations list
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.developerList() 
            })
            // Also invalidate matches as the status may have changed
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

// ============================================
// COMPANY HOOKS
// ============================================

/**
 * Fetch company's conversations list
 */
export function useCompanyConversations(params?: ConversationListParams) {
    return useQuery({
        queryKey: conversationKeys.companyList(params),
        queryFn: () => conversationsApi.getCompanyConversations(params),
    })
}

/**
 * Fetch single conversation detail (for company)
 */
export function useCompanyConversation(id: number) {
    return useQuery({
        queryKey: conversationKeys.companyDetail(id),
        queryFn: () => conversationsApi.getCompanyConversation(id),
        enabled: id > 0,
    })
}

/**
 * Fetch conversation messages (for company)
 */
export function useCompanyMessages(conversationId: number) {
    return useQuery({
        queryKey: conversationKeys.companyMessages(conversationId),
        queryFn: () => conversationsApi.getCompanyMessages(conversationId),
        enabled: conversationId > 0,
        refetchInterval: 30000, // Poll every 30 seconds
    })
}

/**
 * Fetch company's unread count
 */
export function useCompanyConversationUnread() {
    return useQuery({
        queryKey: conversationKeys.companyUnread(),
        queryFn: () => conversationsApi.getCompanyUnreadCount(),
        refetchInterval: 60000, // Poll every minute
    })
}

/**
 * Fetch developers who expressed interest
 */
export function useInterestedDevelopers(jobId?: number) {
    return useQuery({
        queryKey: conversationKeys.interested(jobId),
        queryFn: () => conversationsApi.getInterestedDevelopers(jobId),
    })
}

/**
 * Send message in conversation (as company)
 */
export function useSendCompanyMessage(conversationId: number) {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (message: ConversationMessageCreate) => 
            conversationsApi.sendCompanyMessage(conversationId, message),
        onSuccess: () => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyMessages(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
        },
    })
}

/**
 * Mark messages as read (as company)
 */
export function useMarkCompanyMessagesRead() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (conversationId: number) => 
            conversationsApi.markCompanyMessagesRead(conversationId),
        onSuccess: (_, conversationId) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyUnread() 
            })
        },
    })
}

/**
 * Accept developer's interest (Flow B acceptance)
 */
export function useAcceptInterest() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: ({ conversationId, request }: { 
            conversationId: number; 
            request?: AcceptInterestRequest 
        }) => conversationsApi.acceptInterest(conversationId, request),
        onSuccess: (_, { conversationId }) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.interested() 
            })
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

/**
 * Reject developer's interest (Flow B rejection)
 */
export function useRejectInterest() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: ({ conversationId, request }: { 
            conversationId: number; 
            request?: RejectInterestRequest 
        }) => conversationsApi.rejectInterest(conversationId, request),
        onSuccess: (_, { conversationId }) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.interested() 
            })
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

/**
 * Shortlist a developer (Flow A initiation)
 */
export function useShortlistDeveloper() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (request: ShortlistDeveloperRequest) => 
            conversationsApi.shortlistDeveloper(request),
        onSuccess: () => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

/**
 * Update hiring phase
 */
export function useUpdateHiringPhase() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: ({ conversationId, request }: { 
            conversationId: number; 
            request: UpdatePhaseRequest 
        }) => conversationsApi.updatePhase(conversationId, request),
        onSuccess: (_, { conversationId }) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
        },
    })
}

/**
 * Close a conversation
 */
export function useCloseConversation() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: ({ conversationId, request }: { 
            conversationId: number; 
            request?: CloseConversationRequest 
        }) => conversationsApi.closeConversation(conversationId, request),
        onSuccess: (_, { conversationId }) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

/**
 * Mark candidate as hired
 */
export function useMarkHired() {
    const queryClient = useQueryClient()
    
    return useMutation({
        mutationFn: (conversationId: number) => 
            conversationsApi.markHired(conversationId),
        onSuccess: (_, conversationId) => {
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyDetail(conversationId) 
            })
            queryClient.invalidateQueries({ 
                queryKey: conversationKeys.companyList() 
            })
            queryClient.invalidateQueries({ queryKey: ['matches'] })
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
        },
    })
}
