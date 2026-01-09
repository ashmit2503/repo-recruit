import api from './client'
import { Developer, DeveloperSkill } from '@/types'

export interface DeveloperMetrics {
    overall_score: number
    experience_level: string
    specialization: string
    percentile_rank: number
    total_repositories: number
    analyzed_repositories: number
    total_stars: number
    contribution_years: number
    primary_languages: Record<string, number>
}

export interface DeveloperIntelligenceSummary {
    metrics: DeveloperMetrics
    top_skills: DeveloperSkill[]
    strengths: Array<{
        title: string
        description: string
        icon: string
    }>
    quick_wins: Array<{
        title: string
        description: string
        impact: number
        action: string
    }>
}

export interface RadarChartData {
    labels: string[]
    your_data: number[]
    average_data: number[]
}

export const developersApi = {
    getProfile: async (): Promise<Developer> => {
        const response = await api.get<Developer>('/developers/me/')
        return response.data
    },

    updateProfile: async (data: Partial<Developer>): Promise<Developer> => {
        const response = await api.patch<Developer>('/developers/me/', data)
        return response.data
    },

    reanalyze: async (): Promise<{ status: string; message: string }> => {
        const response = await api.post<{ status: string; message: string }>('/developers/reanalyze/')
        return response.data
    },

    getDeveloperById: async (id: number): Promise<Developer> => {
        const response = await api.get<Developer>(`/developers/${id}/`)
        return response.data
    },

    searchDevelopers: async (params?: {
        search?: string;
        experience_level?: string;
        min_score?: number;
    }): Promise<{ count: number; results: Developer[] }> => {
        const response = await api.get<{ count: number; results: Developer[] }>('/developers/', { params })
        return response.data
    },

    getSkills: async (): Promise<DeveloperSkill[]> => {
        const response = await api.get('/developers/me/skills/')
        const data = response.data
        // The backend may return a paginated response { count, next, previous, results: [...] }
        if (Array.isArray(data)) return data
        if (data && Array.isArray(data.results)) return data.results
        return []
    },

    // Intelligence endpoints
    getIntelligenceSummary: async (): Promise<DeveloperIntelligenceSummary> => {
        const response = await api.get<DeveloperIntelligenceSummary>('/developers/intelligence/summary/')
        return response.data
    },

    getRadarChart: async (): Promise<RadarChartData> => {
        const response = await api.get<RadarChartData>('/developers/intelligence/radar/')
        return response.data
    },

    getComparison: async () => {
        const response = await api.get('/developers/intelligence/compare/')
        return response.data
    },

    getAnalysisProgress: async () => {
        const response = await api.get('/developers/analysis_progress/')
        return response.data
    },
}
