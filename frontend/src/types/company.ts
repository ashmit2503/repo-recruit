import { User } from './user'

export type CompanySize = 'startup' | 'small' | 'medium' | 'large' | 'enterprise'

export interface Company {
    id: number
    user: User
    name: string
    description: string | null
    logo: string | null
    website: string | null
    size: CompanySize | null
    founded_year: number | null
    industry: string | null
    headquarters: string | null
    additional_locations: string[]
    linkedin_url: string | null
    twitter_url: string | null
    github_url: string | null
    contact_email: string | null
    allow_direct_messages: boolean
    jobs_count: number
    created_at: string
    updated_at: string
}

export interface CompanyPublic {
    id: number
    name: string
    description: string | null
    logo: string | null
    website: string | null
    size: CompanySize | null
    industry: string | null
    headquarters: string | null
}
