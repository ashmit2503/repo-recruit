import { CompanyPublic } from './company'
import { ExperienceLevel } from './developer'

export type JobType = 'full_time' | 'part_time' | 'contract' | 'internship'
// Updated to match backend model choices
export type RemoteOption = 'remote' | 'hybrid' | 'onsite'

export interface Job {
    id: number
    company: CompanyPublic
    title: string
    slug: string
    description: string
    job_type: JobType
    experience_level: ExperienceLevel
    years_experience: number | null
    location: string
    remote_option: RemoteOption
    remote_regions: string[]
    salary_min: number | null
    salary_max: number | null
    salary_currency: string
    salary_range_display: string | null
    equity_offered: boolean
    benefits: string[]
    required_skills: string[]
    nice_to_have_skills: string[]
    responsibilities: string | null
    requirements: string | null
    application_url: string | null
    application_email: string | null
    use_internal_apply: boolean
    is_active: boolean
    posted_at: string
    expires_at: string | null
    views_count: number
    applications_count: number
    created_at: string
    updated_at: string
}

export interface JobListItem {
    id: number
    title: string
    slug: string
    company_name: string
    company_logo: string | null
    job_type: JobType
    experience_level: ExperienceLevel
    location: string
    remote_option: RemoteOption
    salary_range_display: string | null
    required_skills: string[]
    posted_at: string
    is_active: boolean
}

export interface JobCreate {
    title: string
    description: string
    job_type: JobType
    experience_level: ExperienceLevel
    years_experience?: number
    location: string
    remote_option: RemoteOption
    remote_regions?: string[]
    salary_min?: number
    salary_max?: number
    salary_currency?: string
    equity_offered?: boolean
    benefits?: string[]
    required_skills: string[]
    nice_to_have_skills?: string[]
    responsibilities?: string
    requirements?: string
    application_url?: string
    application_email?: string
    use_internal_apply?: boolean
    expires_at?: string
}

export interface JobFilters {
    experience_level?: ExperienceLevel
    job_type?: JobType
    remote_option?: RemoteOption
    location?: string
    skills?: string[]
    min_salary?: number
    search?: string
    ordering?: string
}

// Helper function to display remote option nicely
export function formatRemoteOption(option: RemoteOption): string {
    switch (option) {
        case 'remote':
            return 'Remote'
        case 'hybrid':
            return 'Hybrid'
        case 'onsite':
            return 'On-site'
        default:
            return option
    }
}
