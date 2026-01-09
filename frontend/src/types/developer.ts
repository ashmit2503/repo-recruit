import { User } from './user'

export type ExperienceLevel = 'junior' | 'mid' | 'senior' | 'lead'
export type Specialization = 'frontend' | 'backend' | 'fullstack' | 'mobile' | 'devops' | 'data' | 'ml'
export type RemotePreference = 'required' | 'preferred' | 'no_preference'
export type ProfileVisibility = 'public' | 'matched_only' | 'private'

export interface Developer {
    id: number
    user: User
    github_username: string | null
    github_avatar_url: string | null
    github_profile_url: string | null
    github_connected_at: string | null
    is_github_connected: boolean
    full_name: string | null
    bio: string | null
    location: string | null
    website: string | null
    overall_score: number | null
    experience_level: ExperienceLevel | null
    specialization: Specialization | null
    profile_analyzed: boolean
    analysis_date: string | null
    analysis_in_progress: boolean
    analysis_status: string | null
    analysis_total_repos?: number
    analysis_completed_repos?: number
    total_repositories: number
    total_stars: number
    total_forks: number
    total_commits: number
    contribution_years: number
    primary_languages: Record<string, number>
    looking_for_job: boolean
    preferred_locations: string[]
    remote_preference: RemotePreference
    expected_salary_min: number | null
    expected_salary_max: number | null
    salary_currency: string
    job_types_interested: string[]
    profile_visibility: ProfileVisibility
    show_repos: 'all' | 'featured'
    allow_contact: boolean
    created_at: string
    updated_at: string
}

export interface DeveloperPublic {
    id: number
    github_username: string | null
    github_avatar_url: string | null
    full_name: string | null
    bio: string | null
    location: string | null
    overall_score: number | null
    experience_level: ExperienceLevel | null
    specialization: Specialization | null
    total_repositories: number
    total_stars: number
    primary_languages: Record<string, number>
    looking_for_job: boolean
    remote_preference: RemotePreference
    expected_salary_min: number | null
    expected_salary_max: number | null
    salary_currency: string | null
}

export interface DeveloperSkill {
    id: number
    name: string
    category: 'language' | 'framework' | 'database' | 'cloud' | 'tool' | 'other'
    proficiency: number
    is_verified: boolean
    source: 'github' | 'manual'
}

export interface DeveloperInsights {
    overall_score: number
    percentile_rank: number
    experience_level: ExperienceLevel
    strengths: InsightItem[]
    improvements: InsightItem[]
    skill_gaps: SkillGap[]
    peer_comparison: PeerComparison
    market_insights: MarketInsight[]
}

export interface InsightItem {
    title: string
    description: string
    icon?: string
    impact?: number
}

export interface SkillGap {
    skill: string
    market_demand: number
    your_proficiency: number
}

export interface PeerComparison {
    your_score: number
    average_score: number
    percentile: number
    comparison_group: string
}

export interface MarketInsight {
    skill: string
    demand_trend: 'rising' | 'stable' | 'declining'
    job_count: number
}
