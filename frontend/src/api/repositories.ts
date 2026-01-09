import api from './client'
import { Repository, RepositoryListItem, RepositoryFilters } from '@/types'

interface PaginatedResponse<T> {
    count: number
    next: string | null
    previous: string | null
    results: T[]
}

export const repositoriesApi = {
    getAll: async (filters?: RepositoryFilters): Promise<RepositoryListItem[]> => {
        // Backend returns either paginated or array directly depending on configuration
        const response = await api.get<PaginatedResponse<RepositoryListItem> | RepositoryListItem[]>('/repositories/', { params: filters })
        // Handle both paginated and non-paginated responses
        if (Array.isArray(response.data)) {
            return response.data
        }
        return response.data.results || []
    },

    // Get ALL repositories including hidden ones (for developer's own view)
    getAllIncludingHidden: async (filters?: RepositoryFilters): Promise<RepositoryListItem[]> => {
        const response = await api.get<RepositoryListItem[]>('/repositories/all/', { params: filters })
        return response.data
    },

    getById: async (id: number): Promise<Repository> => {
        const response = await api.get<Repository>(`/repositories/${id}/`)
        return response.data
    },

    update: async (id: number, data: { is_featured?: boolean; is_hidden?: boolean }): Promise<Repository> => {
        const response = await api.patch<Repository>(`/repositories/${id}/`, data)
        return response.data
    },

    // Sync repositories by triggering developer profile reanalysis
    // Backend doesn't have /repositories/sync/, so we use /developers/reanalyze/
    sync: async (): Promise<{ status: string; message: string }> => {
        const response = await api.post<{ status: string; message: string }>('/developers/reanalyze/')
        return response.data
    },

    // Toggle featured status
    toggleFeatured: async (id: number): Promise<{ is_featured: boolean }> => {
        const response = await api.post<{ is_featured: boolean }>(`/repositories/${id}/toggle_featured/`)
        return response.data
    },

    // Toggle hidden status
    toggleHidden: async (id: number): Promise<{ is_hidden: boolean }> => {
        const response = await api.post<{ is_hidden: boolean }>(`/repositories/${id}/toggle_hidden/`)
        return response.data
    },

    // Get repository statistics
    getStats: async (): Promise<{
        total_repositories: number
        analyzed_repositories: number
        average_quality_score: number
        total_stars: number
        featured_count: number
        hidden_count: number
        with_tests: number
        with_ci: number
        top_languages: Array<{ name: string; count: number }>
    }> => {
        const response = await api.get('/repositories/stats/')
        return response.data
    },
}
