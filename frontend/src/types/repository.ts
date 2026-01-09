export interface Repository {
    id: number
    github_id: number
    name: string
    full_name: string
    description: string | null
    html_url: string
    homepage: string | null
    is_fork: boolean
    is_private: boolean
    is_archived: boolean
    created_at: string
    updated_at: string
    pushed_at: string
    size_kb: number
    stars: number
    forks: number
    watchers: number
    open_issues: number
    languages: Record<string, number>
    language_percentages: Record<string, number>
    primary_language: string | null
    topics: string[]
    license_name: string | null

    // Quality scores
    quality_score: number | null
    predicted_quality_score: number | null
    documentation_score: number | null
    testing_score: number | null
    activity_score: number | null
    social_score: number | null
    structure_score: number | null

    // Feature flags
    has_readme: boolean
    has_docs: boolean
    has_wiki: boolean
    has_tests: boolean
    has_ci: boolean
    has_license: boolean
    ci_tools: string[]

    // Enhanced content quality
    readme_content_score: number
    has_installation_docs: boolean
    has_usage_examples: boolean
    has_api_docs: boolean
    has_screenshots: boolean
    has_badges: boolean

    // Testing metrics
    test_file_count: number
    has_test_config: boolean
    has_coverage_config: boolean

    // Code quality tools
    has_linter_config: boolean
    has_formatter_config: boolean
    has_type_checking: boolean

    // Structure
    has_proper_structure: boolean
    branch_count: number
    commit_message_quality_score: number

    // Commit analysis
    total_commits: number
    developer_commits: number
    commit_frequency_score: number
    avg_commit_message_length: number

    // PR & Issue analysis
    total_prs: number
    merged_prs: number
    total_issues: number
    closed_issues: number

    // Code complexity
    estimated_loc: number
    file_count: number
    avg_file_size: number
    directory_depth: number

    // Ownership
    ownership_level: string
    ownership_percentage: number

    // Project maturity
    first_commit_date: string | null
    last_commit_date: string | null
    active_months: number
    is_actively_maintained: boolean

    // Community health
    contributor_count: number
    has_contributing_guide: boolean
    has_code_of_conduct: boolean
    has_issue_templates: boolean

    // Detected patterns
    detected_frameworks: string[]
    detected_tools: string[]
    project_type: string

    // Metadata
    ai_summary: string | null
    is_featured: boolean
    is_hidden: boolean
    analyzed_at: string | null
}

export interface RepositoryListItem {
    id: number
    name: string
    full_name: string
    description: string | null
    html_url: string
    primary_language: string | null
    stars: number
    forks: number
    quality_score: number | null
    is_featured: boolean
    is_hidden: boolean
    updated_at: string
}

export interface RepositoryFilters {
    language?: string
    min_score?: number
    max_score?: number
    has_tests?: boolean
    has_ci?: boolean
    is_featured?: boolean
    is_hidden?: boolean
    search?: string
    ordering?: string
}
