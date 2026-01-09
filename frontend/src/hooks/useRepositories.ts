import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { repositoriesApi } from '@/api'
import { RepositoryFilters } from '@/types'

export function useRepositories(filters?: RepositoryFilters) {
    return useQuery({
        queryKey: ['repositories', filters],
        queryFn: () => repositoriesApi.getAll(filters),
    })
}

// Fetches ALL repositories including hidden ones (for developer's own dashboard)
export function useAllRepositories(filters?: RepositoryFilters) {
    return useQuery({
        queryKey: ['repositories-all', filters],
        queryFn: () => repositoriesApi.getAllIncludingHidden(filters),
    })
}

export function useRepository(id: number) {
    return useQuery({
        queryKey: ['repository', id],
        queryFn: () => repositoriesApi.getById(id),
        enabled: !!id,
    })
}

export function useUpdateRepository() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: ({ id, data }: { id: number; data: { is_featured?: boolean; is_hidden?: boolean } }) =>
            repositoriesApi.update(id, data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['repositories'] })
            queryClient.invalidateQueries({ queryKey: ['repositories-all'] })
        },
    })
}

export function useSyncRepositories() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: repositoriesApi.sync,
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['repositories'] })
            queryClient.invalidateQueries({ queryKey: ['repositories-all'] })
            queryClient.invalidateQueries({ queryKey: ['developer'] })
        },
    })
}
