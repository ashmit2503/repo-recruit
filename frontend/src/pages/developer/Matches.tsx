import { useState, useEffect } from 'react'
import { Link, useSearchParams, useNavigate } from 'react-router-dom'
import {
    Briefcase, MapPin, Building2, Clock,
    Heart, X, ExternalLink, Github, RefreshCw, DollarSign, Sparkles,
    TrendingUp, CheckCircle, AlertCircle, Star, MessageSquare
} from 'lucide-react'
import { Button, Card, Badge, Modal, Select } from '@/components/ui'
import { ScoreGauge } from '@/components/charts'
import { useDeveloperMatches, useUpdateMatchStatus, useMatchStats, useDeveloperProfile, useMatch, useDeveloperConversations, useExpressInterest } from '@/hooks'
import { MatchListItem, DeveloperMatchStatus } from '@/types'
import { formatRelativeTime, capitalizeFirst } from '@/utils'
import { cn } from '@/utils'
import { authApi, conversationsApi } from '@/api'
import { formatRemoteOption } from '@/types/job'

type TabType = 'available' | 'interested' | 'discussion'

export default function DeveloperMatches() {
    const navigate = useNavigate()
    const [searchParams, setSearchParams] = useSearchParams()
    const highlightMatchId = searchParams.get('highlight') ? parseInt(searchParams.get('highlight')!) : null
    
    const [selectedMatchId, setSelectedMatchId] = useState<number | null>(null)
    const [activeTab, setActiveTab] = useState<TabType>('available')
    const [minScore, setMinScore] = useState<string>('')
    const [isConnecting, setIsConnecting] = useState(false)

    const { data: profile, isLoading: profileLoading, error: profileError } = useDeveloperProfile()
    const { data: matchesData, isLoading, error: matchesError, refetch } = useDeveloperMatches({
        min_score: minScore ? parseInt(minScore) : undefined,
    })

    const { data: stats } = useMatchStats()
    const { mutate: updateStatus, isPending: isUpdating } = useUpdateMatchStatus()
    const { mutate: expressInterest, isPending: isExpressingInterest } = useExpressInterest()
    const { data: conversationsData } = useDeveloperConversations({ state: 'active' })
    
    // Fetch full match details when a match is selected
    const { data: selectedMatch } = useMatch(selectedMatchId || 0)

    const allMatches = matchesData?.results || []
    const conversations = conversationsData?.results || []
    const minScoreLabel = minScore ? `${minScore}%` : 'Any'
    
    // Filter matches by tab and exclude terminal states (hired/rejected)
    const getFilteredMatches = () => {
        // Exclude matches where the conversation is in terminal state
        const activeMatches = allMatches.filter(match => {
            // Find if there's a conversation for this match's job
            const conversation = conversations.find(conv => 
                conv.job_title === match.job_title && conv.company_name === match.company_name
            )
            // Exclude if conversation is in terminal state
            if (conversation && ['hired', 'rejected', 'closed'].includes(conversation.state)) {
                return false
            }
            return true
        })
        
        switch (activeTab) {
            case 'available':
                return activeMatches.filter(m => m.developer_status === 'pending')
            case 'interested':
                // Show interested matches that don't have an active conversation yet
                return activeMatches.filter(m => {
                    if (m.developer_status !== 'interested') return false
                    // Exclude if company has already accepted (conversation exists and is active)
                    const conversation = conversations.find(conv => 
                        conv.job_title === m.job_title && conv.company_name === m.company_name
                    )
                    return !conversation || conversation.state !== 'active'
                })
            case 'discussion':
                // Show matches where company has accepted (conversation is active)
                return activeMatches.filter(m => {
                    const conversation = conversations.find(conv => 
                        conv.job_title === m.job_title && conv.company_name === m.company_name
                    )
                    return conversation && conversation.state === 'active'
                })
            default:
                return activeMatches
        }
    }
    
    const matches = getFilteredMatches()

    // Handle highlighted match from URL - auto-open modal and scroll
    useEffect(() => {
        if (highlightMatchId && matches.length > 0) {
            // Check if the highlighted match exists in the list
            const matchExists = matches.some(m => m.id === highlightMatchId)
            if (matchExists) {
                setSelectedMatchId(highlightMatchId)
                // Scroll to the match card
                setTimeout(() => {
                    const element = document.getElementById(`match-card-${highlightMatchId}`)
                    if (element) {
                        element.scrollIntoView({ behavior: 'smooth', block: 'center' })
                    }
                }, 100)
                // Clear the highlight param after opening
                setSearchParams({}, { replace: true })
            }
        }
    }, [highlightMatchId, matches, setSearchParams])

    const handleStatusUpdate = (matchId: number, newStatus: DeveloperMatchStatus) => {
        updateStatus({ id: matchId, status: newStatus }, {
            onSuccess: () => {
                setSelectedMatchId(null)
                refetch()
            }
        })
    }
    
    const handleExpressInterest = async (matchId: number, jobId: number) => {
        expressInterest({ job_id: jobId }, {
            onSuccess: () => {
                refetch()
            }
        })
    }
    
    const handleNavigateToConversation = async (jobId: number) => {
        try {
            // Find the conversation for this job
            const conversation = conversations.find(conv => conv.job_id === jobId)
            if (conversation) {
                navigate(`/developer/conversations/${conversation.id}`)
            }
        } catch (error) {
            console.error('Failed to navigate to conversation:', error)
        }
    }

    const handleConnectGithub = async () => {
        try {
            setIsConnecting(true)
            const { authorization_url } = await authApi.getGitHubAuthUrl()
            window.location.href = authorization_url
        } catch (error) {
            console.error('Failed to get GitHub auth URL', error)
            setIsConnecting(false)
        }
    }

    // Helper to get remote badge variant and text
    const getRemoteBadge = (remoteOption: string) => {
        switch (remoteOption) {
            case 'remote':
                return { variant: 'success' as const, text: 'Remote' }
            case 'hybrid':
                return { variant: 'warning' as const, text: 'Hybrid' }
            case 'onsite':
                return { variant: 'default' as const, text: 'On-site' }
            default:
                return { variant: 'default' as const, text: formatRemoteOption(remoteOption as any) }
        }
    }

    // Show error state if API calls fail
    if (profileError || matchesError) {
        return (
            <div className="space-y-6">
                <div>
                    <h1 className="text-h2">Job Matches</h1>
                    <p className="text-text-secondary">Unable to load matches</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-danger/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <AlertCircle className="h-8 w-8 text-danger" />
                    </div>
                    <h3 className="text-h4 mb-2">Error Loading Data</h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-4">
                        {(profileError as Error)?.message || (matchesError as Error)?.message || 'An error occurred while loading your matches.'}
                    </p>
                    <Button onClick={() => window.location.reload()}>
                        <RefreshCw className="h-4 w-4 mr-2" />
                        Retry
                    </Button>
                </Card>
            </div>
        )
    }

    // Show loading state while profile is being fetched
    if (profileLoading) {
        return (
            <div className="space-y-6">
                <div>
                    <h1 className="text-h2">Job Matches</h1>
                    <p className="text-text-secondary">Loading your profile...</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <RefreshCw className="h-8 w-8 text-accent animate-spin" />
                    </div>
                    <h3 className="text-h4 mb-2">Loading...</h3>
                </Card>
            </div>
        )
    }

    // Show analysis in progress state
    if (profile?.analysis_in_progress) {
        const totalRepos = profile.analysis_total_repos || 0
        const completedRepos = profile.analysis_completed_repos || 0
        const progressPercent = totalRepos > 0
            ? Math.round((completedRepos / totalRepos) * 100)
            : 0

        return (
            <div className="space-y-6">
                <div>
                    <h1 className="text-h2">Job Matches</h1>
                    <p className="text-text-secondary">Analyzing your profile...</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <RefreshCw className="h-8 w-8 text-accent animate-spin" />
                    </div>
                    <h3 className="text-h4 mb-2">Finding Your Matches</h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-2">
                        We're analyzing your profile and finding job matches. This will be ready once the analysis completes.
                    </p>
                    {totalRepos > 0 && (
                        <div className="max-w-xs mx-auto mt-4">
                            <div className="h-2 bg-accent/20 rounded-full overflow-hidden">
                                <div
                                    className="h-full bg-accent transition-all duration-300 rounded-full"
                                    style={{ width: `${progressPercent}%` }}
                                />
                            </div>
                            <p className="text-body-sm text-text-muted mt-2">
                                {progressPercent}% complete
                            </p>
                        </div>
                    )}
                    <p className="text-body-sm text-accent mt-4">
                        {profile.analysis_status || 'Processing...'}
                    </p>
                </Card>
            </div>
        )
    }

    // Show connect GitHub / analyze profile state
    if (!profile?.profile_analyzed) {
        const isGitHubConnected = profile?.is_github_connected
        return (
            <div className="space-y-6">
                <div>
                    <h1 className="text-h2">Job Matches</h1>
                    <p className="text-text-secondary">Complete your profile to see matches</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <Briefcase className="h-8 w-8 text-accent" />
                    </div>
                    <h3 className="text-h4 mb-2">
                        {isGitHubConnected ? 'Analyze Your Profile' : 'Connect Your GitHub'}
                    </h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-6">
                        {isGitHubConnected
                            ? 'Analyze your GitHub profile to discover job matches tailored to your skills and experience.'
                            : 'Connect your GitHub account and analyze your profile to find job opportunities that match your skills.'}
                    </p>
                    <div className="flex flex-col sm:flex-row gap-3 justify-center">
                        {!isGitHubConnected ? (
                            <>
                                <Button onClick={handleConnectGithub} isLoading={isConnecting}>
                                    <Github className="h-4 w-4 mr-2" />
                                    Connect GitHub
                                </Button>
                                <Link to="/developer/settings">
                                    <Button variant="ghost">
                                        Go to Settings
                                    </Button>
                                </Link>
                            </>
                        ) : (
                            <Link to="/developer/profile">
                                <Button>
                                    <Github className="h-4 w-4 mr-2" />
                                    Go to Profile
                                </Button>
                            </Link>
                        )}
                    </div>
                </Card>
            </div>
        )
    }

    return (
        <div className="space-y-6">
            {/* Header with Stats */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <Card padding="sm" className="text-center">
                    <div className="text-h3 font-bold text-accent">{stats?.total_matches || 0}</div>
                    <div className="text-body-sm text-text-muted">Total Matches</div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-h3 font-bold text-warning">{stats?.high_quality_matches || 0}</div>
                    <div className="text-body-sm text-text-muted flex items-center justify-center gap-1">
                        <Star className="h-3 w-3" /> 80%+ Match
                    </div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-h3 font-bold text-success">{stats?.interested || 0}</div>
                    <div className="text-body-sm text-text-muted">Interested</div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-h3 font-bold text-primary">{stats?.contacted || 0}</div>
                    <div className="text-body-sm text-text-muted">Contacted</div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-h3 font-bold">{Math.round(stats?.average_score || 0)}%</div>
                    <div className="text-body-sm text-text-muted">Avg Score</div>
                </Card>
            </div>

            {/* Mutual interest banner */}
            {stats?.mutual_interest && stats.mutual_interest > 0 ? (
                <Card className="bg-success/10 border-success/30">
                    <div className="flex items-center gap-3">
                        <div className="h-10 w-10 bg-success/20 rounded-full flex items-center justify-center">
                            <CheckCircle className="h-5 w-5 text-success" />
                        </div>
                        <div>
                            <h4 className="font-medium text-success">Mutual Interest!</h4>
                            <p className="text-body-sm text-text-secondary">
                                {stats.mutual_interest} {stats.mutual_interest === 1 ? 'company has' : 'companies have'} shown interest in you too.
                            </p>
                        </div>
                    </div>
                </Card>
            ) : null}

            {/* Tabs */}
            <div className="border-b border-border">
                <nav className="flex gap-4">
                    {[
                        { 
                            id: 'available', 
                            label: 'Available Matches', 
                            count: allMatches.filter(m => {
                                const conversation = conversations.find(conv => 
                                    conv.job_title === m.job_title && conv.company_name === m.company_name
                                )
                                const isTerminal = conversation && ['hired', 'rejected', 'closed'].includes(conversation.state)
                                return m.developer_status === 'pending' && !isTerminal
                            }).length 
                        },
                        { 
                            id: 'interested', 
                            label: 'Interested', 
                            count: allMatches.filter(m => {
                                if (m.developer_status !== 'interested') return false
                                const conversation = conversations.find(conv => 
                                    conv.job_title === m.job_title && conv.company_name === m.company_name
                                )
                                // Exclude terminal states
                                if (conversation && ['hired', 'rejected', 'closed'].includes(conversation.state)) {
                                    return false
                                }
                                // Exclude if company has already accepted (conversation is active)
                                if (conversation && conversation.state === 'active') {
                                    return false
                                }
                                return true
                            }).length 
                        },
                        { 
                            id: 'discussion', 
                            label: 'In Discussion', 
                            count: conversations.filter(c => c.state === 'active').length 
                        },
                    ].map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id as TabType)}
                            className={cn(
                                "pb-3 px-1 text-sm font-medium border-b-2 transition-colors",
                                activeTab === tab.id 
                                    ? "border-accent text-accent" 
                                    : "border-transparent text-text-secondary hover:text-text-primary"
                            )}
                        >
                            {tab.label}
                            {tab.count > 0 && (
                                <Badge variant="default" size="sm" className="ml-2">
                                    {tab.count}
                                </Badge>
                            )}
                        </button>
                    ))}
                </nav>
            </div>

            {/* Filters */}
            <Card padding="sm">
                <div className="flex flex-wrap gap-4 items-center">
                    <span className="text-body-sm text-text-muted">Filter by:</span>
                    <div className="flex items-center gap-3 min-w-[240px]">
                        <label className="text-body-sm whitespace-nowrap">Min Score: {minScoreLabel}</label>
                        <input
                            type="range"
                            min="0"
                            max="100"
                            step="5"
                            value={minScore || '0'}
                            onChange={(e) => setMinScore(e.target.value === '0' ? '' : e.target.value)}
                            className="flex-1 h-2 bg-background-surface-hover rounded-lg appearance-none cursor-pointer
                                [&::-webkit-slider-thumb]:appearance-none
                                [&::-webkit-slider-thumb]:w-4
                                [&::-webkit-slider-thumb]:h-4
                                [&::-webkit-slider-thumb]:rounded-full
                                [&::-webkit-slider-thumb]:bg-accent
                                [&::-webkit-slider-thumb]:cursor-pointer
                                [&::-moz-range-thumb]:w-4
                                [&::-moz-range-thumb]:h-4
                                [&::-moz-range-thumb]:rounded-full
                                [&::-moz-range-thumb]:bg-accent
                                [&::-moz-range-thumb]:border-0
                                [&::-moz-range-thumb]:cursor-pointer"
                        />
                    </div>
                    <div className="flex-1" />
                    <Button variant="ghost" size="sm" onClick={() => refetch()} isLoading={isLoading}>
                        <RefreshCw className={cn("h-4 w-4 mr-1", isLoading && "animate-spin")} />
                        Refresh
                    </Button>
                </div>
            </Card>

            {/* Match List */}
            {isLoading ? (
                <div className="space-y-4">
                    {[1, 2, 3].map((i) => (
                        <Card key={i} className="animate-pulse">
                            <div className="flex gap-4">
                                <div className="h-16 w-16 bg-background-surface-hover rounded-full" />
                                <div className="flex-1">
                                    <div className="h-6 w-48 bg-background-surface-hover rounded mb-2" />
                                    <div className="h-4 w-32 bg-background-surface-hover rounded" />
                                </div>
                            </div>
                        </Card>
                    ))}
                </div>
            ) : matches.length > 0 ? (
                <div className="space-y-4">
                    {matches.map((match) => {
                        const remoteBadge = getRemoteBadge(match.remote_option || 'onsite')
                        const isNew = new Date(match.created_at).getTime() > Date.now() - 24 * 60 * 60 * 1000
                        const isContacted = match.company_status === 'contacted' || match.company_status === 'interviewing'
                        const isHighlighted = highlightMatchId === match.id
                        
                        return (
                            <Card
                                key={match.id}
                                id={`match-card-${match.id}`}
                                className={cn(
                                    "cursor-pointer hover:border-accent/50 hover:shadow-lg hover:shadow-accent/5 transition-all duration-300 overflow-hidden p-0",
                                    isContacted && "border-success/50 bg-success/5",
                                    match.is_high_quality && !isContacted && "border-warning/30",
                                    isHighlighted && "ring-2 ring-accent ring-offset-2 ring-offset-background"
                                )}
                                onClick={() => setSelectedMatchId(match.id)}
                            >
                                {/* Match Score Bar at Top */}
                                <div
                                    className={cn(
                                        "h-1.5 bg-gradient-to-r",
                                        match.match_score >= 80 ? "from-warning via-success to-warning" :
                                        match.match_score >= 60 ? "from-accent via-success to-accent" :
                                        "from-text-muted via-accent to-text-muted"
                                    )}
                                    style={{ width: `${match.match_score}%` }}
                                />

                                <div className="p-6">
                                    <div className="flex flex-col lg:flex-row gap-6">
                                        {/* Left - Job Info */}
                                        <div className="flex-1">
                                            <div className="flex items-start gap-4">
                                                {/* Company Logo */}
                                                <div className={cn(
                                                    "h-14 w-14 rounded-xl flex items-center justify-center shrink-0 border shadow-lg",
                                                    match.is_high_quality 
                                                        ? "bg-gradient-to-br from-warning/30 via-warning/10 to-transparent border-warning/20 shadow-warning/10"
                                                        : "bg-gradient-to-br from-accent/30 via-accent/10 to-transparent border-accent/20 shadow-accent/10"
                                                )}>
                                                    <Building2 className={cn(
                                                        "h-6 w-6",
                                                        match.is_high_quality ? "text-warning" : "text-accent"
                                                    )} />
                                                </div>
                                                <div className="flex-1 min-w-0">
                                                    <div className="flex items-center gap-2 flex-wrap">
                                                        <h3 className="text-h4 truncate">{match.job_title || 'Job Position'}</h3>
                                                        {isNew && (
                                                            <Badge variant="primary" size="sm" className="flex items-center gap-1">
                                                                <Sparkles className="h-3 w-3" />
                                                                New
                                                            </Badge>
                                                        )}
                                                        {isContacted && (
                                                            <Badge variant="success" size="sm">
                                                                Company Contacted You
                                                            </Badge>
                                                        )}
                                                    </div>
                                                    <p className="text-text-secondary">{match.company_name || 'Company'}</p>

                                                    {/* Job Details Row */}
                                                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 mt-2 text-body-sm text-text-muted">
                                                        {match.location && (
                                                            <span className="flex items-center gap-1">
                                                                <MapPin className="h-3.5 w-3.5" />
                                                                {match.location}
                                                            </span>
                                                        )}
                                                        <Badge variant={remoteBadge.variant} size="sm">
                                                            {remoteBadge.text}
                                                        </Badge>
                                                        {match.experience_level && (
                                                            <Badge variant="default" size="sm">
                                                                {capitalizeFirst(match.experience_level)}
                                                            </Badge>
                                                        )}
                                                        {match.salary_range_display && (
                                                            <span className="flex items-center gap-1 text-success font-medium">
                                                                <DollarSign className="h-3.5 w-3.5" />
                                                                {match.salary_range_display}
                                                            </span>
                                                        )}
                                                        <span className="flex items-center gap-1">
                                                            <Clock className="h-3.5 w-3.5" />
                                                            {formatRelativeTime(match.created_at)}
                                                        </span>
                                                    </div>
                                                </div>
                                            </div>

                                            {/* Skills */}
                                            <div className="mt-4 flex flex-wrap gap-1.5">
                                                {match.matching_skills?.slice(0, 5).map((skill) => (
                                                    <Badge key={skill} variant="success" size="sm">
                                                        ✓ {skill}
                                                    </Badge>
                                                ))}
                                                {match.missing_skills?.slice(0, 2).map((skill) => (
                                                    <Badge key={skill} variant="danger" size="sm">
                                                        {skill}
                                                    </Badge>
                                                ))}
                                                {((match.matching_skills?.length || 0) + (match.missing_skills?.length || 0)) > 7 && (
                                                    <Badge variant="default" size="sm">
                                                        +{(match.matching_skills?.length || 0) + (match.missing_skills?.length || 0) - 7} more
                                                    </Badge>
                                                )}
                                            </div>
                                        </div>

                                        {/* Right - Score & Actions */}
                                        <div className="flex lg:flex-col items-center gap-4 lg:gap-3">
                                            <ScoreGauge score={match.match_score} size="sm" />
                                            
                                            {activeTab === 'available' && (
                                                <div className="flex gap-2">
                                                    <Button
                                                        size="sm"
                                                        variant="primary"
                                                        onClick={(e) => {
                                                            e.stopPropagation()
                                                            handleStatusUpdate(match.id, 'interested')
                                                        }}
                                                        disabled={isUpdating || isExpressingInterest}
                                                        title="I'm interested"
                                                    >
                                                        <Heart className="h-4 w-4" />
                                                        I'm Interested
                                                    </Button>
                                                    <Button
                                                        size="sm"
                                                        variant="ghost"
                                                        onClick={(e) => {
                                                            e.stopPropagation()
                                                            handleStatusUpdate(match.id, 'not_interested')
                                                        }}
                                                        disabled={isUpdating}
                                                        title="Not interested"
                                                    >
                                                        <X className="h-4 w-4" />
                                                    </Button>
                                                </div>
                                            )}
                                            
                                            {activeTab === 'interested' && (
                                                <div className="flex gap-2">
                                                    <Button
                                                        size="sm"
                                                        variant="primary"
                                                        onClick={(e) => {
                                                            e.stopPropagation()
                                                            handleStatusUpdate(match.id, 'pending')
                                                        }}
                                                        disabled={isUpdating}
                                                        title="Remove interest"
                                                    >
                                                        <Heart className="h-4 w-4 fill-current" />
                                                        Interested
                                                    </Button>
                                                    <Button
                                                        size="sm"
                                                        variant="ghost"
                                                        onClick={(e) => {
                                                            e.stopPropagation()
                                                            handleStatusUpdate(match.id, 'not_interested')
                                                        }}
                                                        disabled={isUpdating}
                                                        title="Not interested"
                                                    >
                                                        <X className="h-4 w-4" />
                                                    </Button>
                                                </div>
                                            )}
                                            
                                            {activeTab === 'discussion' && (
                                                <Button
                                                    size="sm"
                                                    variant="primary"
                                                    onClick={(e) => {
                                                        e.stopPropagation()
                                                        // Need to get the job ID to find conversation
                                                        const conversation = conversations.find(conv => 
                                                            conv.job_title === match.job_title
                                                        )
                                                        if (conversation) {
                                                            navigate(`/developer/conversations/${conversation.id}`)
                                                        }
                                                    }}
                                                    title="Open conversation"
                                                >
                                                    <MessageSquare className="h-4 w-4" />
                                                    Message
                                                </Button>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            </Card>
                        )
                    })}
                </div>
            ) : (
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-4">
                        <Briefcase className="h-8 w-8 text-text-muted" />
                    </div>
                    <h3 className="text-h4 mb-2">
                        {activeTab === 'available' && 'No available matches'}
                        {activeTab === 'interested' && 'No jobs marked as interested'}
                        {activeTab === 'discussion' && 'No active discussions'}
                    </h3>
                    <p className="text-text-secondary max-w-md mx-auto">
                        {activeTab === 'available' && (minScore 
                            ? `No matches found with score above ${minScore}%. Try lowering the filter.`
                            : "We're still finding matches for your profile. Check back soon!"
                        )}
                        {activeTab === 'interested' && "Click the Interest button on jobs in Available Matches to mark them as interesting."}
                        {activeTab === 'discussion' && "Companies will move here when they accept your interest and open communication."}
                    </p>
                </Card>
            )}

            {/* Match Detail Modal */}
            <Modal
                open={!!selectedMatch}
                onOpenChange={() => setSelectedMatchId(null)}
                title={selectedMatch?.job.title}
                size="lg"
            >
                {selectedMatch && (
                    <div className="space-y-6">
                        {/* Company header */}
                        <div className="flex items-center gap-4">
                            <div className={cn(
                                "h-16 w-16 rounded-xl flex items-center justify-center",
                                selectedMatch.is_high_quality 
                                    ? "bg-warning/10" 
                                    : "bg-background-surface-hover"
                            )}>
                                <Building2 className={cn(
                                    "h-8 w-8",
                                    selectedMatch.is_high_quality ? "text-warning" : "text-text-muted"
                                )} />
                            </div>
                            <div>
                                <h4 className="text-h4">{selectedMatch.job.company_name || 'Company'}</h4>
                                <div className="flex items-center gap-3 text-text-secondary flex-wrap">
                                    {selectedMatch.job.location && (
                                        <span className="flex items-center gap-1">
                                            <MapPin className="h-4 w-4" />
                                            {selectedMatch.job.location}
                                        </span>
                                    )}
                                    {selectedMatch.job.remote_option && (
                                        <Badge variant={getRemoteBadge(selectedMatch.job.remote_option).variant}>
                                            {getRemoteBadge(selectedMatch.job.remote_option).text}
                                        </Badge>
                                    )}
                                    {selectedMatch.job.salary_range_display && (
                                        <span className="flex items-center gap-1 text-success">
                                            <DollarSign className="h-4 w-4" />
                                            {selectedMatch.job.salary_range_display}
                                        </span>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Match Score with breakdown */}
                        <div className="flex flex-col items-center py-4 border-y border-border">
                            <ScoreGauge score={selectedMatch.match_score} size="md" />
                            {selectedMatch.is_high_quality && (
                                <div className="flex items-center gap-1 mt-2 text-warning">
                                    <Star className="h-4 w-4 fill-current" />
                                    <span className="text-body-sm font-medium">High Quality Match</span>
                                </div>
                            )}
                            {selectedMatch.is_mutual_interest && (
                                <div className="flex items-center gap-1 mt-2 text-success">
                                    <CheckCircle className="h-4 w-4" />
                                    <span className="text-body-sm font-medium">Mutual Interest!</span>
                                </div>
                            )}
                        </div>

                        {/* Company contacted banner */}
                        {(selectedMatch.company_status === 'contacted' || selectedMatch.company_status === 'interviewing') && (
                            <div className="bg-success/10 border border-success/30 rounded-xl p-4">
                                <div className="flex items-center gap-2 text-success">
                                    <CheckCircle className="h-5 w-5" />
                                    <span className="font-medium">
                                        {selectedMatch.company_status === 'interviewing' 
                                            ? 'Interview process started!'
                                            : 'Company has reached out to you!'
                                        }
                                    </span>
                                </div>
                            </div>
                        )}

                        {/* Match explanation */}
                        {selectedMatch.explanation && (
                            <div className="bg-accent/5 border border-accent/20 rounded-xl p-4">
                                <h5 className="font-medium mb-2 flex items-center gap-2">
                                    <TrendingUp className="h-4 w-4 text-accent" />
                                    Why You Match
                                </h5>
                                <p className="text-text-secondary">{selectedMatch.explanation}</p>
                            </div>
                        )}

                        {/* Score breakdown */}
                        <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
                            {[
                                { label: 'Skills', score: selectedMatch.skill_overlap_score },
                                { label: 'Experience', score: selectedMatch.experience_score },
                                { label: 'Location', score: selectedMatch.location_score },
                                { label: 'Projects', score: selectedMatch.project_relevance_score },
                                { label: 'Salary', score: selectedMatch.salary_score },
                            ].map(({ label, score }) => (
                                <div key={label} className="text-center p-2 bg-background-surface rounded-lg">
                                    <div className="text-body-sm text-text-muted">{label}</div>
                                    <div className={cn(
                                        "font-bold",
                                        (score || 0) >= 0.8 ? "text-success" :
                                        (score || 0) >= 0.6 ? "text-warning" : "text-text-secondary"
                                    )}>
                                        {Math.round((score || 0) * 100)}%
                                    </div>
                                </div>
                            ))}
                        </div>

                        {/* Skills breakdown */}
                        <div className="grid md:grid-cols-2 gap-4">
                            <div>
                                <h5 className="font-medium mb-2 text-success flex items-center gap-1">
                                    <CheckCircle className="h-4 w-4" />
                                    Matching Skills ({selectedMatch.matching_skills?.length || 0})
                                </h5>
                                <div className="flex flex-wrap gap-2">
                                    {selectedMatch.matching_skills?.length > 0 ? (
                                        selectedMatch.matching_skills.map((skill) => (
                                            <Badge key={skill} variant="success">{skill}</Badge>
                                        ))
                                    ) : (
                                        <span className="text-text-muted text-body-sm">None identified</span>
                                    )}
                                </div>
                            </div>
                            <div>
                                <h5 className="font-medium mb-2 text-danger flex items-center gap-1">
                                    <AlertCircle className="h-4 w-4" />
                                    Skills to Learn ({selectedMatch.missing_skills?.length || 0})
                                </h5>
                                <div className="flex flex-wrap gap-2">
                                    {selectedMatch.missing_skills?.length > 0 ? (
                                        selectedMatch.missing_skills.map((skill) => (
                                            <Badge key={skill} variant="danger">{skill}</Badge>
                                        ))
                                    ) : (
                                        <span className="text-text-muted text-body-sm">None - you have all required skills!</span>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Relevant projects */}
                        {selectedMatch.relevant_projects && selectedMatch.relevant_projects.length > 0 && (
                            <div>
                                <h5 className="font-medium mb-3 flex items-center gap-2">
                                    <Github className="h-4 w-4" />
                                    Your Relevant Projects
                                </h5>
                                <div className="space-y-2">
                                    {selectedMatch.relevant_projects.map((project) => (
                                        <a
                                            key={project.id}
                                            href={project.html_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="flex items-center justify-between p-3 border border-border rounded-lg hover:border-accent/50 transition-colors"
                                        >
                                            <span className="font-medium">{project.name}</span>
                                            <div className="flex items-center gap-2">
                                                {project.quality_score && (
                                                    <Badge variant="primary">{project.quality_score}%</Badge>
                                                )}
                                                <ExternalLink className="h-4 w-4 text-text-muted" />
                                            </div>
                                        </a>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Actions */}
                        <div className="flex gap-4 pt-4 border-t border-border">
                            {activeTab === 'available' && (
                                <>
                                    <Button
                                        className="flex-1"
                                        variant="primary"
                                        onClick={() => handleStatusUpdate(selectedMatch.id, 'interested')}
                                        disabled={isUpdating}
                                    >
                                        <Heart className="h-4 w-4" />
                                        I'm Interested
                                    </Button>
                                    <Button
                                        variant="ghost"
                                        onClick={() => handleStatusUpdate(selectedMatch.id, 'not_interested')}
                                        disabled={isUpdating}
                                    >
                                        <X className="h-4 w-4" />
                                        Not for Me
                                    </Button>
                                </>
                            )}
                            {activeTab === 'interested' && (
                                <>
                                    <Button
                                        className="flex-1"
                                        variant="secondary"
                                        onClick={() => handleStatusUpdate(selectedMatch.id, 'pending')}
                                        disabled={isUpdating}
                                    >
                                        <Heart className="h-4 w-4 fill-current" />
                                        Remove Interest
                                    </Button>
                                    <Button
                                        variant="ghost"
                                        onClick={() => handleStatusUpdate(selectedMatch.id, 'not_interested')}
                                        disabled={isUpdating}
                                    >
                                        <X className="h-4 w-4" />
                                        Not for Me
                                    </Button>
                                </>
                            )}
                            {activeTab === 'discussion' && (
                                <Button
                                    className="flex-1"
                                    variant="primary"
                                    onClick={() => {
                                        const conversation = conversations.find(conv => 
                                            conv.job_title === selectedMatch.job.title
                                        )
                                        if (conversation) {
                                            navigate(`/developer/conversations/${conversation.id}`)
                                        }
                                    }}
                                >
                                    <MessageSquare className="h-4 w-4 mr-2" />
                                    Open Conversation
                                </Button>
                            )}
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    )
}
