import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { jobsApi } from '@/api'
import { JobCreate, JobFilters } from '@/types'

export function useJobs(filters?: JobFilters) {
    return useQuery({
        queryKey: ['jobs', filters],
        queryFn: () => jobsApi.getAll(filters),
    })
}

export function useJob(id: number) {
    return useQuery({
        queryKey: ['job', id],
        queryFn: () => jobsApi.getById(id),
        enabled: !!id,
    })
}

export function useCompanyJobs() {
    return useQuery({
        queryKey: ['jobs', 'company'],
        queryFn: jobsApi.getCompanyJobs,
    })
}

export function useCreateJob() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (data: JobCreate) => jobsApi.create(data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
        },
    })
}

export function useUpdateJob() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: ({ id, data }: { id: number; data: Partial<JobCreate> }) =>
            jobsApi.update(id, data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
        },
    })
}

export function useDeleteJob() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (id: number) => jobsApi.delete(id),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
        },
    })
}

export function useDeactivateJob() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (slug: string) => jobsApi.deactivate(slug),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
        },
    })
}

export function usePublishJob() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (slug: string) => jobsApi.publish(slug),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
        },
    })
}
