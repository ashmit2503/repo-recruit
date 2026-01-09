import api from './client'
import { Company } from '@/types'

export const companiesApi = {
    getProfile: async (): Promise<Company> => {
        const response = await api.get<Company>('/companies/me/')
        return response.data
    },

    updateProfile: async (data: Partial<Company>): Promise<Company> => {
        const response = await api.patch<Company>('/companies/me/', data)
        return response.data
    },

    uploadLogo: async (file: File): Promise<{ logo: string }> => {
        const formData = new FormData()
        formData.append('logo', file)
        const response = await api.post<{ logo: string }>('/companies/me/logo/', formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        })
        return response.data
    },

    getDashboardStats: async (): Promise<{
        active_jobs: number
        total_matches: number
        developers_contacted: number
        response_rate: number
        recent_matches: Array<{
            id: number
            developer_name: string
            developer_avatar: string | null
            match_score: number
            job_title: string
            skills: string[]
        }>
    }> => {
        const response = await api.get('/companies/dashboard/')
        return response.data
    },

    searchDevelopers: async (params: {
        skills?: string[]
        experience_level?: string
        min_score?: number
        looking_for_job?: boolean
        location?: string
        remote_preference?: string
    }) => {
        const response = await api.get('/companies/search/', { params })
        return response.data
    },
}
