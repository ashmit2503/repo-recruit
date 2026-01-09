import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { matchesApi } from '@/api'
import { MatchFilters, DeveloperMatchStatus } from '@/types'

export function useDeveloperMatches(filters?: MatchFilters) {
    return useQuery({
        queryKey: ['matches', 'developer', filters],
        queryFn: () => matchesApi.getDeveloperMatches(filters),
    })
}

export function useMatch(id: number) {
    return useQuery({
        queryKey: ['match', id],
        queryFn: () => matchesApi.getMatchById(id),
        enabled: !!id,
    })
}

export function useUpdateMatchStatus() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: ({ id, status }: { id: number; status: DeveloperMatchStatus }) =>
            matchesApi.updateMatchStatus(id, status),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

export function useJobMatches(jobId: number, filters?: MatchFilters) {
    return useQuery({
        queryKey: ['matches', 'job', jobId, filters],
        queryFn: () => matchesApi.getJobMatches(jobId, filters),
        enabled: !!jobId,
    })
}

export function useContactDeveloper() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: ({ matchId, message }: { matchId: number; message: { subject: string; body: string } }) =>
            matchesApi.contactDeveloper(matchId, message),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['matches'] })
        },
    })
}

export function useContactDeveloperDirectly() {
    return useMutation({
        mutationFn: ({ developerId, message }: { developerId: number; message: { subject: string; body: string } }) =>
            matchesApi.contactDeveloperDirectly(developerId, message),
    })
}

export function useMatchStats() {
    return useQuery({
        queryKey: ['matches', 'developer', 'stats'],
        queryFn: matchesApi.getMatchStats,
    })
}

export function useCompanyMatchStats() {
    return useQuery({
        queryKey: ['matches', 'company', 'stats'],
        queryFn: matchesApi.getCompanyMatchStats,
    })
}

export function useMatchesByJob() {
    return useQuery({
        queryKey: ['matches', 'company', 'by_job'],
        queryFn: matchesApi.getMatchesByJob,
    })
}

export function useMatchRecommendations() {
    return useQuery({
        queryKey: ['matches', 'developer', 'recommendations'],
        queryFn: matchesApi.getMatchRecommendations,
    })
}
