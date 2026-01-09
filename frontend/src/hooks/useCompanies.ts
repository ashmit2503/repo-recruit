import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { companiesApi } from '@/api'
import { Company } from '@/types'

export function useCompanyProfile() {
    return useQuery<Company>({
        queryKey: ['company', 'profile'],
        queryFn: companiesApi.getProfile,
    })
}

export function useUpdateCompanyProfile() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (data: Partial<Company>) => companiesApi.updateProfile(data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['company', 'profile'] })
        },
    })
}

export function useUploadCompanyLogo() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: (file: File) => companiesApi.uploadLogo(file),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['company', 'profile'] })
        },
    })
}
