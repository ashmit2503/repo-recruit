import api from './client'
import { 
    Match, 
    MatchListItem,
    MatchCompany, 
    MatchFilters, 
    DeveloperMatchStatus, 
    ContactMessage, 
    MatchStats, 
    CompanyMatchStats, 
    MatchRecommendation,
    MatchMessage,
    MatchMessageCreate,
    MatchMessagesResponse,
    MatchCommunicationHistoryResponse
} from '@/types'

interface PaginatedResponse<T> {
    count: number
    next: string | null
    previous: string | null
    results: T[]
}

export const matchesApi = {
    // Developer endpoints
    getDeveloperMatches: async (filters?: MatchFilters): Promise<PaginatedResponse<MatchListItem>> => {
        const response = await api.get<PaginatedResponse<MatchListItem>>('/matches/developer/', { params: filters })
        return response.data
    },

    getMatchById: async (id: number): Promise<Match> => {
        const response = await api.get<Match>(`/matches/developer/${id}/`)
        return response.data
    },

    updateMatchStatus: async (id: number, status: DeveloperMatchStatus): Promise<{ status: string; message: string }> => {
        // Backend uses separate endpoints for interested/not_interested/pending
        let endpoint: string
        if (status === 'interested') {
            endpoint = `/matches/developer/${id}/interested/`
        } else if (status === 'not_interested') {
            endpoint = `/matches/developer/${id}/not_interested/`
        } else {
            // Reset to pending (remove interest)
            endpoint = `/matches/developer/${id}/reset_interest/`
        }
        const response = await api.post<{ status: string; message: string }>(endpoint)
        return response.data
    },

    // Company endpoints
    getJobMatches: async (jobId: number, filters?: MatchFilters): Promise<PaginatedResponse<MatchCompany>> => {
        const response = await api.get<PaginatedResponse<MatchCompany>>('/matches/company/', {
            params: { ...filters, job_id: jobId }
        })
        return response.data
    },

    /**
     * @deprecated Use sendCompanyMessage instead
     */
    contactDeveloper: async (matchId: number, message: { subject: string; body: string }): Promise<{ message: ContactMessage; status: string }> => {
        const response = await api.post<{ message: ContactMessage; status: string }>(`/matches/company/${matchId}/contact/`, message)
        return response.data
    },

    shortlistDeveloper: async (matchId: number, notes?: string): Promise<{ status: string; message: string }> => {
        const response = await api.post<{ status: string; message: string }>(`/matches/company/${matchId}/shortlist/`, { notes })
        return response.data
    },

    acceptDeveloper: async (matchId: number, notes?: string): Promise<{ status: string; message: string }> => {
        const response = await api.post<{ status: string; message: string }>(`/matches/company/${matchId}/accept/`, { notes })
        return response.data
    },

    rejectCandidate: async (matchId: number, reason?: string): Promise<{ status: string; message: string }> => {
        const response = await api.post<{ status: string; message: string }>(`/matches/company/${matchId}/reject/`, { reason })
        return response.data
    },

    updateCompanyStatus: async (matchId: number, status: string): Promise<{ status: string; message: string }> => {
        const response = await api.post<{ status: string; message: string }>(`/matches/company/${matchId}/update_status/`, { status })
        return response.data
    },

    // Contact a developer directly (without a match)
    contactDeveloperDirectly: async (developerId: number, message: { subject: string; body: string }): Promise<{ success: boolean; message: string }> => {
        const response = await api.post<{ success: boolean; message: string }>(`/developers/${developerId}/contact/`, message)
        return response.data
    },

    getMatchStats: async (): Promise<MatchStats> => {
        const response = await api.get<MatchStats>('/matches/developer/stats/')
        return response.data
    },

    getCompanyMatchStats: async (): Promise<CompanyMatchStats> => {
        const response = await api.get<CompanyMatchStats>('/matches/company/stats/')
        return response.data
    },

    getMatchesByJob: async (): Promise<Array<{
        id: number
        title: string
        is_active: boolean
        match_count: number
        high_quality_count: number
        interested_count: number
        avg_score: number | null
    }>> => {
        const response = await api.get('/matches/company/by_job/')
        return response.data
    },

    getMatchRecommendations: async (): Promise<{ recommendations: MatchRecommendation[] }> => {
        const response = await api.get<{ recommendations: MatchRecommendation[] }>('/matches/developer/recommendations/')
        return response.data
    },

    // ============================================
    // MATCH MESSAGING ENDPOINTS
    // ============================================

    // Developer messaging
    getDeveloperMatchMessages: async (matchId: number): Promise<MatchMessagesResponse> => {
        const response = await api.get<MatchMessagesResponse>(`/matches/developer/${matchId}/messages/`)
        return response.data
    },

    sendDeveloperMessage: async (matchId: number, message: MatchMessageCreate): Promise<{ message: MatchMessage; status: string }> => {
        const response = await api.post<{ message: MatchMessage; status: string }>(
            `/matches/developer/${matchId}/send_message/`,
            message
        )
        return response.data
    },

    markDeveloperMessagesRead: async (matchId: number): Promise<{ status: string }> => {
        const response = await api.post<{ status: string }>(`/matches/developer/${matchId}/mark_read/`)
        return response.data
    },

    getDeveloperCommunicationHistory: async (matchId: number): Promise<MatchCommunicationHistoryResponse> => {
        const response = await api.get<MatchCommunicationHistoryResponse>(
            `/matches/developer/${matchId}/communication_history/`
        )
        return response.data
    },

    // Company messaging
    getCompanyMatchMessages: async (matchId: number): Promise<MatchMessagesResponse> => {
        const response = await api.get<MatchMessagesResponse>(`/matches/company/${matchId}/messages/`)
        return response.data
    },

    sendCompanyMessage: async (matchId: number, message: MatchMessageCreate): Promise<{ message: MatchMessage; status: string }> => {
        const response = await api.post<{ message: MatchMessage; status: string }>(
            `/matches/company/${matchId}/send_message/`,
            message
        )
        return response.data
    },

    markCompanyMessagesRead: async (matchId: number): Promise<{ status: string }> => {
        const response = await api.post<{ status: string }>(`/matches/company/${matchId}/mark_read/`)
        return response.data
    },

    getCompanyCommunicationHistory: async (matchId: number): Promise<MatchCommunicationHistoryResponse> => {
        const response = await api.get<MatchCommunicationHistoryResponse>(
            `/matches/company/${matchId}/communication_history/`
        )
        return response.data
    },
}
