import api from './client'
import { Job, JobListItem, JobCreate, JobFilters } from '@/types'

interface PaginatedResponse<T> {
    count: number
    next: string | null
    previous: string | null
    results: T[]
}

export const jobsApi = {
    getAll: async (filters?: JobFilters): Promise<PaginatedResponse<JobListItem>> => {
        const response = await api.get<PaginatedResponse<JobListItem>>('/jobs/', { params: filters })
        return response.data
    },

    getById: async (id: number): Promise<Job> => {
        // Backend uses slug, but for backwards compatibility we try with id first
        const response = await api.get<Job>(`/jobs/${id}/`)
        return response.data
    },

    getBySlug: async (slug: string): Promise<Job> => {
        const response = await api.get<Job>(`/jobs/${slug}/`)
        return response.data
    },

    create: async (data: JobCreate): Promise<Job> => {
        const response = await api.post<Job>('/jobs/', data)
        return response.data
    },

    update: async (id: number, data: Partial<JobCreate>): Promise<Job> => {
        const response = await api.patch<Job>(`/jobs/${id}/`, data)
        return response.data
    },

    updateBySlug: async (slug: string, data: Partial<JobCreate>): Promise<Job> => {
        const response = await api.patch<Job>(`/jobs/${slug}/`, data)
        return response.data
    },

    delete: async (id: number): Promise<void> => {
        await api.delete(`/jobs/${id}/`)
    },

    getCompanyJobs: async (): Promise<JobListItem[]> => {
        // Backend endpoint is /jobs/my_jobs/ not /jobs/my/
        const response = await api.get<JobListItem[]>('/jobs/my_jobs/')
        return response.data
    },

    deactivate: async (slug: string): Promise<{ message: string }> => {
        // Backend uses unpublish action with slug
        const response = await api.post<{ message: string }>(`/jobs/${slug}/unpublish/`)
        return response.data
    },

    publish: async (slug: string): Promise<{ message: string; posted_at: string }> => {
        const response = await api.post<{ message: string; posted_at: string }>(`/jobs/${slug}/publish/`)
        return response.data
    },

    markAsFilled: async (slug: string): Promise<{ message: string }> => {
        const response = await api.post<{ message: string }>(`/jobs/${slug}/mark_filled/`)
        return response.data
    },
}
