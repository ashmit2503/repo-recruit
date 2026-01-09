import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useState, useEffect, useRef, useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Github, MapPin, Globe, Calendar, Share2, Code, Zap, RefreshCw, ExternalLink, Star, GitFork, Briefcase, TrendingUp } from 'lucide-react'
import { Button, Card, Badge, Avatar, SkeletonProfile } from '@/components/ui'
import { ScoreGauge, LanguageBar } from '@/components/charts'
import { useDeveloperProfile, useDeveloperSkills, useReanalyzeDeveloper, useRepositories, useAnalysisProgress } from '@/hooks'
import { formatDate, capitalizeFirst, getScoreColor, formatNumber, getLanguageColor } from '@/utils'
import { authApi } from '@/api'

export default function DeveloperProfile() {
    const { data: profile, isLoading: profileLoading, refetch: refetchProfile } = useDeveloperProfile()
    const { data: skills, error: skillsError, isLoading: skillsLoading, refetch: refetchSkills } = useDeveloperSkills()
    const { data: repositories, refetch: refetchRepositories } = useRepositories({ is_featured: true })
    const { mutate: reanalyze, isPending: isReanalyzing } = useReanalyzeDeveloper()
    const { search } = useLocation()
    const navigate = useNavigate()
    const queryClient = useQueryClient()
    const [isJustConnected, setIsJustConnected] = useState(false)
    const [analysisState, setAnalysisState] = useState<'idle' | 'triggering' | 'analyzing'>('idle')
    const hasTriggeredAnalysis = useRef(false)
    const hasProcessedCallback = useRef(false)

    // Fetch analysis progress if analysis is in progress OR if we just connected (optimistic)
    const { data: analysisProgress } = useAnalysisProgress(!!profile?.analysis_in_progress || isJustConnected || analysisState !== 'idle')

    // Monitor analysis status to refetch data when complete
    const prevAnalysisInProgress = useRef(profile?.analysis_in_progress)

    // Refresh all data when analysis completes
    const refreshAllData = useCallback(() => {
        // Reset cache and force fresh fetch for all developer-related queries
        queryClient.resetQueries({ queryKey: ['developer'] })
        queryClient.resetQueries({ queryKey: ['repositories'] })
        queryClient.resetQueries({ queryKey: ['matches'] })
        // Trigger refetches
        refetchProfile()
        refetchSkills()
        refetchRepositories()
    }, [queryClient, refetchProfile, refetchSkills, refetchRepositories])

    useEffect(() => {
        // If analysis was in progress and now is not, it means it just finished
        if (prevAnalysisInProgress.current && !profile?.analysis_in_progress) {
            refreshAllData()
            setIsJustConnected(false)
            setAnalysisState('idle')
            hasTriggeredAnalysis.current = false
        }

        // Update ref
        prevAnalysisInProgress.current = profile?.analysis_in_progress
    }, [profile?.analysis_in_progress, refreshAllData])

    // Handle GitHub connection callback and auto-trigger analysis
    useEffect(() => {
        const params = new URLSearchParams(search)
        const urlError = params.get('error')
        const githubStatus = params.get('github')

        if (urlError) {
            // Convert error codes to user-friendly messages
            const errorMessages: Record<string, string> = {
                'github_already_connected': 'This GitHub account is already connected to another user.',
                'token_exchange_failed': 'Failed to connect to GitHub. Please try again.',
                'token_error': 'GitHub authentication error. Please try again.',
                'no_token': 'No access token received from GitHub. Please try again.',
                'fetch_failed': 'Failed to fetch your GitHub profile. Please try again.',
                'invalid_state': 'Authentication session expired. Please try again.',
                'github_denied': 'GitHub authorization was denied.',
                'not_developer': 'Only developer accounts can connect GitHub.',
                'update_failed': 'Failed to update your profile. Please try again.',
            }
            const message = errorMessages[urlError] || urlError.replace(/_/g, ' ')
            setError(message)
            navigate('/developer/profile', { replace: true })
            return
        }

        if (githubStatus === 'connected' && !hasProcessedCallback.current) {
            hasProcessedCallback.current = true

            // Immediately set UI state to show analysis is starting
            setIsJustConnected(true)
            setAnalysisState('triggering')
            hasTriggeredAnalysis.current = true

            // Clear URL param first to prevent re-processing
            navigate('/developer/profile', { replace: true })

            // Reset the query cache to ensure we get fresh data
            queryClient.resetQueries({ queryKey: ['developer', 'profile'] })

            // Poll for the updated profile state with fresh data
            const checkAnalysisStatus = async (attempts = 0) => {
                const maxAttempts = 10
                const delay = 1000 // 1 second between attempts

                if (attempts >= maxAttempts) {
                    reanalyze()
                    setAnalysisState('analyzing')
                    return
                }

                try {
                    const freshProfile = await refetchProfile()
                    const data = freshProfile.data

                    if (data?.analysis_in_progress) {
                        setAnalysisState('analyzing')
                        return
                    }

                    if (data?.is_github_connected && !data?.analysis_in_progress && !data?.profile_analyzed) {
                        if (attempts >= 3) {
                            reanalyze()
                            setAnalysisState('analyzing')
                            return
                        }
                    }

                    if (data?.profile_analyzed && !data?.analysis_in_progress) {
                        setIsJustConnected(false)
                        setAnalysisState('idle')
                        return
                    }

                    // Continue polling
                    setTimeout(() => checkAnalysisStatus(attempts + 1), delay)
                } catch (error) {
                    console.error('Error checking profile status:', error)
                    setTimeout(() => checkAnalysisStatus(attempts + 1), delay)
                }
            }

            // Start polling after a short delay to allow backend to process
            setTimeout(() => checkAnalysisStatus(0), 500)
        }
    }, [search, navigate, queryClient, reanalyze, refetchProfile])

    // Update analysis state when backend updates
    useEffect(() => {
        if (profile?.analysis_in_progress) {
            setAnalysisState('analyzing')
            setIsJustConnected(true) // Keep showing analysis UI
        } else if (analysisState === 'analyzing' && !profile?.analysis_in_progress && profile?.profile_analyzed) {
            // Analysis just completed
            setAnalysisState('idle')
            setIsJustConnected(false)
        }
    }, [profile?.analysis_in_progress, profile?.profile_analyzed, analysisState])

    const [error, setError] = useState<string | null>(null)
    const [shareStatus, setShareStatus] = useState<string | null>(null)

    const handleShare = async () => {
        const profileUrl = window.location.origin + '/developer/profile/' + profile?.id

        // Try native share API first (mobile)
        if (navigator.share) {
            try {
                await navigator.share({
                    title: `${profile?.full_name || profile?.github_username}'s Developer Profile`,
                    text: `Check out ${profile?.full_name || profile?.github_username}'s developer profile on RepoRecruit`,
                    url: profileUrl,
                })
                return
            } catch (err) {
                // User cancelled or share failed, fall back to clipboard
            }
        }

        // Fall back to clipboard
        try {
            await navigator.clipboard.writeText(profileUrl)
            setShareStatus('Link copied to clipboard!')
            setTimeout(() => setShareStatus(null), 3000)
        } catch (err) {
            setShareStatus('Failed to copy link')
            setTimeout(() => setShareStatus(null), 3000)
        }
    }

    const handleConnectGithub = async () => {
        try {
            setError(null)
            const { authorization_url } = await authApi.getGitHubAuthUrl()
            window.location.href = authorization_url
        } catch (err) {
            console.error('Failed to get GitHub auth URL', err)
            const apiError = err as { response?: { status?: number }; message?: string }
            // Provide user-friendly error messages
            if (apiError.response?.status && apiError.response.status >= 500) {
                setError('Server error. Please try again later.')
            } else if (apiError.message?.includes('Network Error')) {
                setError('Unable to connect to server. Please check your internet connection.')
            } else {
                setError(apiError.message || 'Failed to connect to GitHub')
            }
        }
    }

    if (profileLoading) {
        return <SkeletonProfile />
    }

    if (!profile) {
        return (
            <div className="text-center py-12">
                <p className="text-text-secondary">Failed to load profile</p>
            </div>
        )
    }

    const experienceLabel = profile.experience_level
        ? capitalizeFirst(profile.experience_level)
        : 'Unknown'

    const specializationLabel = profile.specialization
        ? capitalizeFirst(profile.specialization)
        : 'Unknown'

    const isAnalyzing = profile.analysis_in_progress || isJustConnected || analysisState !== 'idle'

    return (
        <div className="space-y-6">
            {error && (
                <div className="bg-red-50 text-red-600 p-4 rounded-lg border border-red-200">
                    {error}
                </div>
            )}
            {/* Profile Header */}
            <Card className="flex flex-col md:flex-row gap-6">
                <Avatar
                    src={profile.github_avatar_url}
                    fallback={profile.full_name || profile.github_username || 'U'}
                    size="xl"
                />
                <div className="flex-1">
                    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                        <div>
                            <h1 className="text-h2 mb-1">
                                {profile.full_name || profile.github_username || 'Developer'}
                            </h1>
                            {profile.github_username && (
                                <a
                                    href={profile.github_profile_url || `https://github.com/${profile.github_username}`}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1 text-text-secondary hover:text-accent font-mono"
                                >
                                    <Github className="h-4 w-4" />
                                    @{profile.github_username}
                                    <ExternalLink className="h-3 w-3" />
                                </a>
                            )}
                        </div>
                        <div className="flex gap-2">
                            {profile.is_github_connected && (
                                <Button
                                    variant="secondary"
                                    size="sm"
                                    onClick={() => reanalyze()}
                                    isLoading={isReanalyzing || isAnalyzing}
                                    disabled={isAnalyzing}
                                >
                                    <RefreshCw className={`h-4 w-4 ${isAnalyzing ? 'animate-spin' : ''}`} />
                                    {isAnalyzing ? 'Analyzing...' : (profile.profile_analyzed ? 'Re-analyze' : 'Analyze Profile')}
                                </Button>
                            )}
                            <Button variant="ghost" size="sm" onClick={handleShare}>
                                <Share2 className="h-4 w-4" />
                                {shareStatus || 'Share'}
                            </Button>
                        </div>
                    </div>

                    {profile.bio && (
                        <p className="text-text-secondary mt-4">{profile.bio}</p>
                    )}

                    <div className="flex flex-wrap gap-4 mt-4 text-body-sm text-text-muted">
                        {profile.location && (
                            <span className="flex items-center gap-1">
                                <MapPin className="h-4 w-4" />
                                {profile.location}
                            </span>
                        )}
                        {profile.website && (
                            <a
                                href={profile.website}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="flex items-center gap-1 hover:text-accent"
                            >
                                <Globe className="h-4 w-4" />
                                Website
                            </a>
                        )}
                        {profile.created_at && (
                            <span className="flex items-center gap-1">
                                <Calendar className="h-4 w-4" />
                                Joined {formatDate(profile.created_at)}
                            </span>
                        )}
                    </div>
                </div>
            </Card>

            {/* Analysis Progress Banner */}
            {isAnalyzing && (
                <Card className="bg-accent/10 border-accent/30">
                    <div className="flex items-center gap-4">
                        <div className="h-12 w-12 bg-accent/20 rounded-full flex items-center justify-center">
                            <RefreshCw className="h-6 w-6 text-accent animate-spin" />
                        </div>
                        <div className="flex-1">
                            <h3 className="font-medium text-accent">
                                {analysisState === 'triggering' ? 'Starting Analysis...' : 'Analyzing Your GitHub Profile'}
                            </h3>
                            <p className="text-body-sm text-text-secondary">
                                {analysisProgress?.status
                                    ? analysisProgress.status
                                    : analysisState === 'triggering'
                                        ? 'Connecting to GitHub and preparing analysis...'
                                        : 'Fetching and analyzing your repositories...'}
                            </p>
                            {/* Progress Bar */}
                            {analysisProgress?.total_repos > 0 && (
                                <div className="mt-2">
                                    <div className="h-2 bg-accent/20 rounded-full overflow-hidden">
                                        <div
                                            className="h-full bg-accent transition-all duration-300 rounded-full"
                                            style={{ width: `${analysisProgress.percentage || 0}%` }}
                                        />
                                    </div>
                                    <p className="text-caption text-text-muted mt-1">
                                        {analysisProgress.completed_repos} of {analysisProgress.total_repos} repositories analyzed
                                    </p>
                                </div>
                            )}
                        </div>
                        {analysisProgress?.percentage !== undefined && (
                            <div className="text-right">
                                <div className="text-2xl font-bold text-accent">{analysisProgress.percentage}%</div>
                                <div className="text-caption text-text-muted">Complete</div>
                            </div>
                        )}
                    </div>
                </Card>
            )}

            {/* Main Profile Content - Only show if analyzed */}
            {profile.profile_analyzed && !isAnalyzing ? (
                <>
                    {/* Stats Overview */}
                    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                        <Card padding="sm" className="text-center">
                            <ScoreGauge score={profile.overall_score || 0} size="sm" />
                            <p className="text-body-sm text-text-muted mt-2">Overall Score</p>
                        </Card>
                        <Card padding="sm" className="flex flex-col items-center justify-center">
                            <div className="flex items-baseline gap-1 mb-1">
                                <Star className="h-5 w-5 text-warning fill-current" />
                                <span className="text-h3 font-bold">{formatNumber(profile.total_stars)}</span>
                            </div>
                            <p className="text-body-sm text-text-muted">Total Stars</p>
                        </Card>
                        <Card padding="sm" className="flex flex-col items-center justify-center">
                            <div className="text-h3 font-bold text-accent mb-1">
                                {profile.total_repositories}
                            </div>
                            <p className="text-body-sm text-text-muted">Repositories</p>
                        </Card>
                        <Card padding="sm" className="flex flex-col items-center justify-center">
                            <div className="text-h3 font-bold mb-1">
                                {formatNumber(profile.total_commits || 0)}
                            </div>
                            <p className="text-body-sm text-text-muted">Total Commits</p>
                        </Card>
                    </div>

                    {/* Developer Info Cards */}
                    <div className="grid md:grid-cols-3 gap-4">
                        <Card className="flex items-start gap-3">
                            <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center shrink-0">
                                <Briefcase className="h-5 w-5 text-accent" />
                            </div>
                            <div>
                                <p className="text-body-sm text-text-muted">Experience Level</p>
                                <p className="font-medium">{experienceLabel}</p>
                            </div>
                        </Card>
                        <Card className="flex items-start gap-3">
                            <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center shrink-0">
                                <Code className="h-5 w-5 text-accent" />
                            </div>
                            <div>
                                <p className="text-body-sm text-text-muted">Specialization</p>
                                <p className="font-medium">{specializationLabel}</p>
                            </div>
                        </Card>
                        <Card className="flex items-start gap-3">
                            <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center shrink-0">
                                <TrendingUp className="h-5 w-5 text-accent" />
                            </div>
                            <div>
                                <p className="text-body-sm text-text-muted">Job Status</p>
                                <p className="font-medium">
                                    {profile.looking_for_job ? (
                                        <span className="text-success">Looking for opportunities</span>
                                    ) : (
                                        <span className="text-text-muted">Not looking</span>
                                    )}
                                </p>
                            </div>
                        </Card>
                    </div>

                    {/* Languages and Skills Row */}
                    <div className="grid md:grid-cols-2 gap-6">
                        {/* Primary Languages */}
                        <Card>
                            <h3 className="text-h4 mb-4">Primary Languages</h3>
                            {profile.primary_languages && Object.keys(profile.primary_languages).length > 0 ? (
                                <LanguageBar languages={profile.primary_languages} maxBars={5} />
                            ) : (
                                <p className="text-text-muted">No languages detected yet</p>
                            )}
                        </Card>

                        {/* Top Skills */}
                        <Card>
                            <div className="flex items-center justify-between mb-4">
                                <h3 className="text-h4">Top Skills</h3>
                                <Link to="/developer/insights" className="text-body-sm text-accent hover:underline">
                                    View all
                                </Link>
                            </div>
                            {skillsLoading ? (
                                <p className="text-text-muted">Loading skills...</p>
                            ) : skillsError ? (
                                <div className="text-error text-sm">
                                    Failed to load skills: {(skillsError as Error).message || String(skillsError)}
                                    {(skillsError as { response?: { status?: number } })?.response?.status === 401 && (
                                        <>
                                            <br />You are not authenticated. Please log in again.
                                        </>
                                    )}
                                </div>
                            ) : skills && skills.length > 0 ? (
                                <div className="flex flex-wrap gap-2">
                                    {skills.slice(0, 12).map((skill) => (
                                        <Badge
                                            key={skill.id}
                                            variant={skill.is_verified ? 'primary' : 'default'}
                                        >
                                            {skill.name}
                                            {skill.is_verified && <span className="ml-1">✓</span>}
                                        </Badge>
                                    ))}
                                </div>
                            ) : (
                                <p className="text-text-muted">Skills will appear after analysis or if you are logged in.</p>
                            )}
                        </Card>
                    </div>

                    {/* Featured Repositories */}
                    <Card>
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="text-h4">Featured Repositories</h3>
                            <Link to="/developer/repositories" className="text-body-sm text-accent hover:underline">
                                View all
                            </Link>
                        </div>
                        {repositories && repositories.length > 0 ? (
                            <div className="grid md:grid-cols-2 gap-4">
                                {repositories.slice(0, 4).map((repo) => (
                                    <div
                                        key={repo.id}
                                        className="border border-border rounded-xl p-4 hover:border-border-hover transition-colors"
                                    >
                                        <div className="flex items-start justify-between mb-2">
                                            <a
                                                href={repo.html_url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="font-medium text-text-primary hover:text-accent flex items-center gap-1"
                                            >
                                                {repo.name}
                                                <ExternalLink className="h-3 w-3" />
                                            </a>
                                            {repo.quality_score !== null && (
                                                <span className={`text-body-sm font-bold ${getScoreColor(repo.quality_score)}`}>
                                                    {repo.quality_score}
                                                </span>
                                            )}
                                        </div>
                                        {repo.description && (
                                            <p className="text-body-sm text-text-muted line-clamp-2 mb-3">
                                                {repo.description}
                                            </p>
                                        )}
                                        <div className="flex items-center gap-4 text-body-sm text-text-muted">
                                            {repo.primary_language && (
                                                <span className="flex items-center gap-1">
                                                    <span
                                                        className="h-3 w-3 rounded-full"
                                                        style={{ backgroundColor: getLanguageColor(repo.primary_language) }}
                                                    />
                                                    {repo.primary_language}
                                                </span>
                                            )}
                                            <span className="flex items-center gap-1">
                                                <Star className="h-3 w-3" />
                                                {repo.stars}
                                            </span>
                                            <span className="flex items-center gap-1">
                                                <GitFork className="h-3 w-3" />
                                                {repo.forks}
                                            </span>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <p className="text-text-muted">No featured repositories yet. Star your best work!</p>
                        )}
                    </Card>
                </>
            ) : !isAnalyzing && (
                <Card className="py-12 flex flex-col items-center justify-center text-center">
                    <div className={`p-4 rounded-full mb-6 ${profile.is_github_connected ? 'bg-success/10' : 'bg-accent/10'}`}>
                        <Github className={`h-12 w-12 ${profile.is_github_connected ? 'text-success' : 'text-accent'}`} />
                    </div>
                    <h3 className="text-h3 mb-2">
                        {profile.is_github_connected
                            ? 'Ready to Analyze Your Profile'
                            : 'Connect GitHub to Build Your Profile'}
                    </h3>
                    <p className="text-text-secondary max-w-md mb-6">
                        {profile.is_github_connected
                            ? 'Your GitHub account is connected. Start the analysis to generate your portfolio, insights, and job matches.'
                            : 'Connect your GitHub account to let us analyze your code quality, skills, and generate your developer portfolio.'}
                    </p>

                    {profile.analysis_status && profile.analysis_status.startsWith('Error') && (
                        <div className="mb-6 p-3 bg-red-50 text-red-600 rounded-md text-sm max-w-md">
                            {profile.analysis_status}
                        </div>
                    )}

                    {!profile.is_github_connected ? (
                        <Button size="lg" onClick={handleConnectGithub}>
                            <Github className="h-5 w-5 mr-2" />
                            Connect GitHub
                        </Button>
                    ) : (
                        <div className="flex gap-4">
                            <Button size="lg" variant="secondary" onClick={handleConnectGithub}>
                                <RefreshCw className="h-5 w-5 mr-2" />
                                Re-Connect
                            </Button>
                            <Button
                                size="lg"
                                onClick={() => reanalyze()}
                                isLoading={isReanalyzing}
                            >
                                <Zap className="h-5 w-5 mr-2" />
                                Start Analysis
                            </Button>
                        </div>
                    )}
                </Card>
            )}
        </div>
    )
}