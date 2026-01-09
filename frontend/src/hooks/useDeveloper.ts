import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { developersApi, DeveloperIntelligenceSummary, RadarChartData } from '@/api'
import { Developer } from '@/types'

export function useDeveloperProfile() {
    return useQuery({
        queryKey: ['developer', 'profile'],
        queryFn: developersApi.getProfile,
        // Shorter stale time during analysis to ensure UI updates
        staleTime: 0, // Always consider stale to ensure fresh data after GitHub callback
        refetchInterval: (query) => {
            const data = query.state.data
            // Poll every 2 seconds if analysis is in progress
            return data?.analysis_in_progress ? 2000 : false
        },
    })
}

export function useDeveloperById(id: number) {
    return useQuery({
        queryKey: ['developer', 'view', id],
        queryFn: () => developersApi.getDeveloperById(id),
        enabled: !!id,
    })
}

export function useSearchDevelopers(params?: {
    search?: string;
    experience_level?: string;
    min_score?: number;
}) {
    return useQuery({
        queryKey: ['developers', 'search', params],
        queryFn: () => developersApi.searchDevelopers(params),
    })
}

export function useAnalysisProgress(enabled: boolean) {
    return useQuery({
        queryKey: ['developer', 'analysis_progress'],
        queryFn: developersApi.getAnalysisProgress,
        enabled: enabled,
        staleTime: 0, // Always fetch fresh data
        refetchInterval: 1000,
    })
}

export function useUpdateDeveloperProfile() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (data: Partial<Developer>) => developersApi.updateProfile(data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['developer', 'profile'] })
        },
    })
}

export function useDeveloperSkills() {
    return useQuery({
        queryKey: ['developer', 'skills'],
        queryFn: developersApi.getSkills,
    })
}

export function useReanalyzeDeveloper() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: developersApi.reanalyze,
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['developer'] })
        },
    })
}

export function useDeveloperIntelligenceSummary() {
    return useQuery<DeveloperIntelligenceSummary>({
        queryKey: ['developer', 'intelligence', 'summary'],
        queryFn: developersApi.getIntelligenceSummary,
    })
}

export function useDeveloperRadarChart() {
    return useQuery<RadarChartData>({
        queryKey: ['developer', 'intelligence', 'radar'],
        queryFn: developersApi.getRadarChart,
    })
}

export function useDeveloperComparison() {
    return useQuery({
        queryKey: ['developer', 'intelligence', 'compare'],
        queryFn: developersApi.getComparison,
    })
}
