import { useState, useEffect } from 'react'
import { useParams, Link, useSearchParams, useNavigate } from 'react-router-dom'
import {
    Users, Mail, Star, MapPin, Github, ExternalLink, Eye,
    CheckCircle, Heart, Briefcase, Clock, DollarSign, Filter,
    TrendingUp, RefreshCw, UserCheck, UserX, ThumbsUp, ThumbsDown
} from 'lucide-react'
import { Button, Card, Badge, Avatar, Modal, Input, Select } from '@/components/ui'
import { ScoreGauge } from '@/components/charts'
import { useJob, useJobMatches, useContactDeveloper, useCompanyMatchStats } from '@/hooks'
import { MatchCompany, CompanyMatchStatus } from '@/types'
import { capitalizeFirst, formatRelativeTime } from '@/utils'
import { cn } from '@/utils'
import { matchesApi, conversationsApi } from '@/api'

type TabType = 'all' | 'interested' | 'shortlisted'

export default function JobMatches() {
    const { jobId } = useParams<{ jobId: string }>()
    const [searchParams, setSearchParams] = useSearchParams()
    const highlightMatchId = searchParams.get('highlight') ? parseInt(searchParams.get('highlight')!) : null
    const tabFromUrl = searchParams.get('tab') as TabType | null
    
    const [activeTab, setActiveTab] = useState<TabType>(tabFromUrl || 'all')
    const [selectedMatch, setSelectedMatch] = useState<MatchCompany | null>(null)
    const [contactOpen, setContactOpen] = useState(false)
    const [contactSubject, setContactSubject] = useState('')
    const [contactBody, setContactBody] = useState('')
    const [minScore, setMinScore] = useState<string>('')
    const [companyStatus, setCompanyStatus] = useState<string>('')
    
    const navigate = useNavigate()

    const { data: job } = useJob(parseInt(jobId || '0'))
    
    // Fetch all matches (not filtered by interested)
    const { data: allMatchesData, isLoading: allLoading, refetch: refetchAll } = useJobMatches(parseInt(jobId || '0'), {
        min_score: minScore ? parseInt(minScore) : undefined,
        company_status: companyStatus as CompanyMatchStatus | undefined,
    })
    
    // Fetch only interested developers
    const { data: interestedData, isLoading: interestedLoading, refetch: refetchInterested } = useJobMatches(parseInt(jobId || '0'), {
        interested_only: true,
    })
    
    const { mutate: contact, isPending: isSending } = useContactDeveloper()

    const allMatches = allMatchesData?.results || []
    // Filter interested matches to only show those who are still pending (not yet accepted/shortlisted)
    const interestedMatches = (interestedData?.results || []).filter(m => m.company_status === 'pending')
    const shortlistedMatches = allMatches.filter(m => m.company_status === 'shortlisted')
    
    const isLoading = activeTab === 'all' ? allLoading : activeTab === 'interested' ? interestedLoading : allLoading
    const refetch = async () => {
        await Promise.all([refetchAll(), refetchInterested()])
    }

    // Handle tab from URL parameter
    useEffect(() => {
        if (tabFromUrl && ['all', 'interested', 'shortlisted'].includes(tabFromUrl)) {
            setActiveTab(tabFromUrl)
        }
    }, [tabFromUrl])

    // Handle highlighted match from URL - auto-select and scroll
    useEffect(() => {
        // Wait for data to load and tab to be set correctly
        if (!highlightMatchId || isLoading) return
        
        // Determine which list to search based on tab
        let matchToHighlight: MatchCompany | undefined
        const currentTab = tabFromUrl || activeTab
        
        if (currentTab === 'interested' && interestedMatches.length > 0) {
            matchToHighlight = interestedMatches.find(m => m.id === highlightMatchId)
        } else if (currentTab === 'shortlisted' && shortlistedMatches.length > 0) {
            matchToHighlight = shortlistedMatches.find(m => m.id === highlightMatchId)
        }
        
        // If not found in specific tab, search all matches
        if (!matchToHighlight && allMatches.length > 0) {
            matchToHighlight = allMatches.find(m => m.id === highlightMatchId)
        }
        
        if (matchToHighlight) {
            setSelectedMatch(matchToHighlight)
            // Scroll to the match card
            setTimeout(() => {
                const element = document.getElementById(`match-card-${highlightMatchId}`)
                if (element) {
                    element.scrollIntoView({ behavior: 'smooth', block: 'center' })
                }
            }, 200)
            // Clear the highlight param after opening (keep tab)
            const newParams = new URLSearchParams(searchParams)
            newParams.delete('highlight')
            setSearchParams(newParams, { replace: true })
        }
    }, [highlightMatchId, allMatches, interestedMatches, shortlistedMatches, activeTab, tabFromUrl, isLoading, setSearchParams, searchParams])

    // Get current tab's matches
    const getCurrentMatches = () => {
        switch (activeTab) {
            case 'interested':
                return interestedMatches
            case 'shortlisted':
                return shortlistedMatches
            default:
                // Exclude shortlisted matches from "All Matches" tab
                return allMatches.filter(m => m.company_status !== 'shortlisted')
        }
    }
    
    const matches = getCurrentMatches()

    // Calculate quick stats from all matches
    const totalMatches = allMatches.filter(m => m.company_status !== 'shortlisted').length
    const highQualityMatches = allMatches.filter(m => m.match_score >= 80 && m.company_status !== 'shortlisted').length
    const interestedCount = interestedMatches.length
    const pendingInterestedCount = interestedMatches.filter(m => m.company_status === 'pending').length
    const shortlistedCount = shortlistedMatches.length
    const mutualInterestCount = allMatches.filter(m => m.is_mutual_interest).length

    const handleContact = () => {
        if (selectedMatch && contactSubject && contactBody) {
            contact({
                matchId: selectedMatch.id,
                message: { subject: contactSubject, body: contactBody },
            }, {
                onSuccess: () => {
                    setContactOpen(false)
                    setContactSubject('')
                    setContactBody('')
                    refetch()
                },
            })
        }
    }

    const handleShortlist = async (match: MatchCompany) => {
        try {
            await matchesApi.shortlistDeveloper(match.id)
            
            // Close the modal if open
            setSelectedMatch(null)
            
            // Refetch both lists to update UI
            await refetch()
        } catch (error) {
            console.error('Failed to shortlist', error)
        }
    }

    const handleAccept = async (match: MatchCompany) => {
        try {
            // Accept the developer in the match system
            await matchesApi.acceptDeveloper(match.id)
            
            // Create a conversation by shortlisting (which also creates conversation)
            // The backend will create or get existing conversation
            await conversationsApi.shortlistDeveloper({
                job_id: parseInt(jobId || '0'),
                developer_id: match.developer.id,
                intro_message: `Hi ${match.developer.full_name || match.developer.github_username}, we're interested in discussing the ${job?.title || 'position'} with you!`
            })
            
            // Close the modal if open
            setSelectedMatch(null)
            
            // Refetch both lists to update UI
            await refetch()
        } catch (error) {
            console.error('Failed to accept', error)
        }
    }

    const handleReject = async (match: MatchCompany) => {
        try {
            await matchesApi.rejectCandidate(match.id)
            
            // Close the modal if open
            setSelectedMatch(null)
            
            // Refetch both lists to update UI
            await refetch()
        } catch (error) {
            console.error('Failed to reject', error)
        }
    }

    const getStatusBadge = (match: MatchCompany) => {
        if (match.company_status === 'accepted') {
            return <Badge variant="success">Accepted</Badge>
        }
        if (match.company_status === 'hired') {
            return <Badge variant="success">Hired</Badge>
        }
        if (match.company_status === 'interviewing') {
            return <Badge variant="primary">Interviewing</Badge>
        }
        if (match.company_status === 'contacted') {
            return <Badge variant="warning">Contacted</Badge>
        }
        if (match.company_status === 'shortlisted') {
            return <Badge variant="primary">Shortlisted</Badge>
        }
        if (match.company_status === 'rejected') {
            return <Badge variant="danger">Rejected</Badge>
        }
        if (match.developer_status === 'interested') {
            return <Badge variant="success" size="sm">
                <Heart className="h-3 w-3 mr-1 fill-current" />
                Interested
            </Badge>
        }
        return null
    }

    const renderMatchCard = (match: MatchCompany, showAcceptReject: boolean = false) => {
        const isHighlighted = highlightMatchId === match.id
        
        return (
            <Card
                key={match.id}
                id={`match-card-${match.id}`}
                className={cn(
                    "cursor-pointer hover:border-accent/50 transition-all",
                    match.is_mutual_interest && "border-success/50 bg-success/5",
                    match.is_high_quality && !match.is_mutual_interest && "border-warning/30",
                    isHighlighted && "ring-2 ring-accent ring-offset-2 ring-offset-background"
                )}
                onClick={() => setSelectedMatch(match)}
            >
                <div className="flex flex-col lg:flex-row gap-6">
                    {/* Developer Info */}
                    <div className="flex items-start gap-4 flex-1">
                        <Avatar
                            src={match.developer.github_avatar_url}
                            fallback={match.developer.full_name || match.developer.github_username || 'D'}
                            size="lg"
                        />
                        <div>
                            <div className="flex items-center gap-2 flex-wrap">
                                <h3 className="text-h4 mb-1">
                                    {match.developer.full_name || match.developer.github_username || 'Developer'}
                                </h3>
                                {getStatusBadge(match)}
                                {match.is_mutual_interest && (
                                    <Badge variant="success" size="sm">
                                        <CheckCircle className="h-3 w-3 mr-1" />
                                        Mutual Match!
                                    </Badge>
                                )}
                            </div>
                            <div className="flex items-center gap-3 text-body-sm text-text-muted flex-wrap">
                                {match.developer.github_username && (
                                    <span className="flex items-center gap-1 font-mono">
                                        <Github className="h-4 w-4" />
                                        @{match.developer.github_username}
                                    </span>
                                )}
                                {match.developer.location && (
                                    <span className="flex items-center gap-1">
                                        <MapPin className="h-4 w-4" />
                                        {match.developer.location}
                                    </span>
                            )}
                            {match.developer_responded_at && (
                                <span className="flex items-center gap-1 text-success">
                                    <Clock className="h-4 w-4" />
                                    Responded {formatRelativeTime(match.developer_responded_at)}
                                </span>
                            )}
                        </div>
                        <div className="flex items-center gap-2 mt-2 flex-wrap">
                            <Badge variant="primary" size="sm">
                                {capitalizeFirst(match.developer.experience_level || 'unknown')}
                            </Badge>
                            <Badge variant="default" size="sm">
                                {match.developer.total_repositories} repos
                            </Badge>
                            <Badge variant="default" size="sm">
                                <Star className="h-3 w-3 mr-1" />
                                {match.developer.total_stars}
                            </Badge>
                            {match.developer.expected_salary_min && (
                                <Badge variant="default" size="sm">
                                    <DollarSign className="h-3 w-3" />
                                    {match.developer.expected_salary_min?.toLocaleString()}
                                    {match.developer.expected_salary_max && ` - ${match.developer.expected_salary_max.toLocaleString()}`}
                                </Badge>
                            )}
                        </div>
                    </div>
                </div>

                {/* Skills */}
                <div className="flex-1">
                    <p className="text-body-sm text-text-muted mb-2">Matching Skills</p>
                    <div className="flex flex-wrap gap-1">
                        {match.matching_skills.slice(0, 6).map((skill) => (
                            <Badge key={skill} variant="success" size="sm">{skill}</Badge>
                        ))}
                        {match.matching_skills.length > 6 && (
                            <Badge variant="default" size="sm">+{match.matching_skills.length - 6}</Badge>
                        )}
                    </div>
                    {match.missing_skills.length > 0 && (
                        <>
                            <p className="text-body-sm text-text-muted mb-1 mt-2">Missing</p>
                            <div className="flex flex-wrap gap-1">
                                {match.missing_skills.slice(0, 3).map((skill) => (
                                    <Badge key={skill} variant="danger" size="sm">{skill}</Badge>
                                ))}
                                {match.missing_skills.length > 3 && (
                                    <Badge variant="default" size="sm">+{match.missing_skills.length - 3}</Badge>
                                )}
                            </div>
                        </>
                    )}
                </div>

                {/* Score & Actions */}
                <div className="flex lg:flex-col items-center gap-3">
                    <ScoreGauge score={match.match_score} size="sm" />
                    <div className="flex flex-wrap gap-2">
                        <Link
                            to={`/company/developers/${match.developer.id}`}
                            onClick={(e) => e.stopPropagation()}
                        >
                            <Button size="sm" variant="secondary">
                                <Eye className="h-4 w-4" />
                                <span className="ml-1">View Profile</span>
                            </Button>
                        </Link>
                        
                        {/* Show Message button only for shortlisted/contacted developers (not pending) */}
                        {match.company_status !== 'pending' && (
                            <Button
                                size="sm"
                                onClick={async (e) => {
                                    e.stopPropagation()
                                    try {
                                        // Fetch company conversations to find the one for this match
                                        const conversations = await conversationsApi.getCompanyConversations({
                                            job_id: parseInt(jobId || '0'),
                                            include_closed: true,
                                        })
                                        // Find conversation with this developer
                                        const conversation = conversations.results.find(
                                            c => c.developer_id === match.developer.id
                                        )
                                        if (conversation) {
                                            // Check if conversation is closed/terminal
                                            if (['rejected', 'hired', 'closed', 'archived'].includes(conversation.state)) {
                                                // Don't navigate to closed conversations
                                                return
                                            }
                                            navigate(`/company/conversations/${conversation.id}`)
                                        } else {
                                            // Create conversation if not exists
                                            const response = await conversationsApi.shortlistDeveloper({
                                                job_id: parseInt(jobId || '0'),
                                                developer_id: match.developer.id,
                                                intro_message: `Hi ${match.developer.full_name || match.developer.github_username}, let's discuss the ${job?.title || 'position'}.`
                                            })
                                            if (response.conversation_id) {
                                                navigate(`/company/conversations/${response.conversation_id}`)
                                            }
                                        }
                                    } catch (error) {
                                        console.error('Failed to navigate to conversation', error)
                                    }
                                }}
                            >
                                <Mail className="h-4 w-4" />
                                <span className="ml-1">Message</span>
                            </Button>
                        )}
                        
                        {/* Accept/Reject for interested developers */}
                        {showAcceptReject && match.developer_status === 'interested' && match.company_status === 'pending' && (
                            <>
                                <Button
                                    size="sm"
                                    className="bg-success text-white hover:bg-success/90"
                                    onClick={(e) => {
                                        e.stopPropagation()
                                        handleAccept(match)
                                    }}
                                >
                                    <ThumbsUp className="h-4 w-4" />
                                    <span className="ml-1">Accept</span>
                                </Button>
                                <Button
                                    size="sm"
                                    variant="secondary"
                                    className="border-danger text-danger hover:bg-danger/10"
                                    onClick={(e) => {
                                        e.stopPropagation()
                                        handleReject(match)
                                    }}
                                >
                                    <ThumbsDown className="h-4 w-4" />
                                    <span className="ml-1">Reject</span>
                                </Button>
                            </>
                        )}
                        
                        {/* Shortlist for all tab */}
                        {!showAcceptReject && match.company_status === 'pending' && (
                            <Button
                                size="sm"
                                variant="secondary"
                                onClick={(e) => {
                                    e.stopPropagation()
                                    handleShortlist(match)
                                }}
                            >
                                <UserCheck className="h-4 w-4" />
                                <span className="ml-1">Shortlist</span>
                            </Button>
                        )}
                    </div>
                </div>
            </div>
        </Card>
        )
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <Card>
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div>
                        <div className="flex items-center gap-2">
                            <h1 className="text-h2">{job?.title || 'Job Matches'}</h1>
                            {job?.is_active ? (
                                <Badge variant="success" size="sm">Active</Badge>
                            ) : (
                                <Badge variant="default" size="sm">Inactive</Badge>
                            )}
                        </div>
                        <div className="flex items-center gap-4 text-text-secondary mt-1">
                            {job?.location && (
                                <span className="flex items-center gap-1">
                                    <MapPin className="h-4 w-4" />
                                    {job.location}
                                </span>
                            )}
                            {job?.remote_option === 'remote' && (
                                <Badge variant="success" size="sm">Remote</Badge>
                            )}
                            {job?.remote_option === 'hybrid' && (
                                <Badge variant="warning" size="sm">Hybrid</Badge>
                            )}
                        </div>
                    </div>
                    <div className="flex items-center gap-6">
                        <div className="text-center">
                            <div className="text-h3 font-bold">{totalMatches}</div>
                            <div className="text-body-sm text-text-muted">Total</div>
                        </div>
                        <div className="text-center">
                            <div className="text-h3 font-bold text-warning">{highQualityMatches}</div>
                            <div className="text-body-sm text-text-muted flex items-center gap-1">
                                <Star className="h-3 w-3" /> 80%+
                            </div>
                        </div>
                        <div className="text-center">
                            <div className="text-h3 font-bold text-success">{interestedCount}</div>
                            <div className="text-body-sm text-text-muted flex items-center gap-1">
                                <Heart className="h-3 w-3" /> Interested
                            </div>
                        </div>
                        {mutualInterestCount > 0 && (
                            <div className="text-center">
                                <div className="text-h3 font-bold text-primary">{mutualInterestCount}</div>
                                <div className="text-body-sm text-text-muted">Mutual</div>
                            </div>
                        )}
                    </div>
                </div>
            </Card>

            {/* Tabs */}
            <Card padding="none">
                <div className="flex border-b border-border">
                    <button
                        className={cn(
                            "flex-1 px-4 py-3 text-center font-medium transition-colors",
                            activeTab === 'all'
                                ? "text-accent border-b-2 border-accent bg-accent/5"
                                : "text-text-muted hover:text-text-primary hover:bg-background-surface-hover"
                        )}
                        onClick={() => setActiveTab('all')}
                    >
                        <Users className="h-4 w-4 inline mr-2" />
                        All Matches
                        <Badge variant="default" size="sm" className="ml-2">{totalMatches}</Badge>
                    </button>
                    <button
                        className={cn(
                            "flex-1 px-4 py-3 text-center font-medium transition-colors relative",
                            activeTab === 'interested'
                                ? "text-accent border-b-2 border-accent bg-accent/5"
                                : "text-text-muted hover:text-text-primary hover:bg-background-surface-hover"
                        )}
                        onClick={() => setActiveTab('interested')}
                    >
                        <Heart className="h-4 w-4 inline mr-2" />
                        Interested Candidates
                        <Badge variant="success" size="sm" className="ml-2">{interestedCount}</Badge>
                        {pendingInterestedCount > 0 && (
                            <span className="absolute top-1 right-1 h-5 w-5 bg-danger text-white text-xs rounded-full flex items-center justify-center">
                                {pendingInterestedCount}
                            </span>
                        )}
                    </button>
                    <button
                        className={cn(
                            "flex-1 px-4 py-3 text-center font-medium transition-colors",
                            activeTab === 'shortlisted'
                                ? "text-accent border-b-2 border-accent bg-accent/5"
                                : "text-text-muted hover:text-text-primary hover:bg-background-surface-hover"
                        )}
                        onClick={() => setActiveTab('shortlisted')}
                    >
                        <UserCheck className="h-4 w-4 inline mr-2" />
                        Shortlisted
                        <Badge variant="primary" size="sm" className="ml-2">{shortlistedCount}</Badge>
                    </button>
                </div>
            </Card>

            {/* Tab-specific info banner */}
            {activeTab === 'interested' && pendingInterestedCount > 0 && (
                <Card className="bg-success/10 border-success/30">
                    <div className="flex items-center gap-3">
                        <div className="h-10 w-10 bg-success/20 rounded-full flex items-center justify-center">
                            <Heart className="h-5 w-5 text-success fill-current" />
                        </div>
                        <div className="flex-1">
                            <h4 className="font-medium text-success">Developers Are Interested!</h4>
                            <p className="text-body-sm text-text-secondary">
                                {pendingInterestedCount} developer{pendingInterestedCount !== 1 ? 's have' : ' has'} shown interest in this position. 
                                Accept or reject them to let them know your decision.
                            </p>
                        </div>
                    </div>
                </Card>
            )}

            {/* Filters - only show for "All Matches" tab */}
            {activeTab === 'all' && (
                <Card padding="sm">
                    <div className="flex flex-wrap gap-4 items-center">
                        <Filter className="h-4 w-4 text-text-muted" />
                        <div className="flex items-center gap-3 min-w-[240px]">
                            <label className="text-body-sm whitespace-nowrap">Min Score: {minScore || '0'}%</label>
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
                        <Select
                            options={[
                                { value: '', label: 'All Status' },
                                { value: 'pending', label: 'Not Reviewed' },
                                { value: 'shortlisted', label: 'Shortlisted' },
                                { value: 'contacted', label: 'Contacted' },
                                { value: 'interviewing', label: 'Interviewing' },
                                { value: 'accepted', label: 'Accepted' },
                                { value: 'rejected', label: 'Rejected' },
                            ]}
                            value={companyStatus}
                            onValueChange={setCompanyStatus}
                            placeholder="Your Status"
                            className="w-44"
                        />
                        <div className="flex-1" />
                        <Button variant="ghost" size="sm" onClick={() => refetch()} isLoading={isLoading}>
                            <RefreshCw className={cn("h-4 w-4 mr-1", isLoading && "animate-spin")} />
                            Refresh
                        </Button>
                    </div>
                </Card>
            )}

            {/* Refresh for other tabs */}
            {activeTab !== 'all' && (
                <div className="flex justify-end">
                    <Button variant="ghost" size="sm" onClick={() => refetch()} isLoading={isLoading}>
                        <RefreshCw className={cn("h-4 w-4 mr-1", isLoading && "animate-spin")} />
                        Refresh
                    </Button>
                </div>
            )}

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
                    {matches.map((match) => renderMatchCard(match, activeTab === 'interested'))}
                </div>
            ) : (
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-4">
                        {activeTab === 'interested' ? (
                            <Heart className="h-8 w-8 text-text-muted" />
                        ) : activeTab === 'shortlisted' ? (
                            <UserCheck className="h-8 w-8 text-text-muted" />
                        ) : (
                            <Users className="h-8 w-8 text-text-muted" />
                        )}
                    </div>
                    <h3 className="text-h4 mb-2">
                        {activeTab === 'interested' 
                            ? "No interested candidates yet"
                            : activeTab === 'shortlisted'
                                ? "No shortlisted candidates"
                                : "No matches found"
                        }
                    </h3>
                    <p className="text-text-secondary max-w-md mx-auto">
                        {activeTab === 'interested'
                            ? "Developers who express interest in this job will appear here. You can then accept or reject them."
                            : activeTab === 'shortlisted'
                                ? "Add candidates to your shortlist from the All Matches tab to see them here."
                                : minScore 
                                    ? `No matches above ${minScore}% score. Try lowering the filter.`
                                    : "Matches will appear here as developers are analyzed."
                        }
                    </p>
                </Card>
            )}

            {/* Contact Modal */}
            <Modal
                open={contactOpen}
                onOpenChange={setContactOpen}
                title="Contact Developer"
                size="md"
            >
                <div className="space-y-4">
                    {selectedMatch && (
                        <div className="flex items-center gap-3 p-3 bg-background-surface rounded-lg">
                            <Avatar
                                src={selectedMatch.developer.github_avatar_url}
                                fallback={selectedMatch.developer.full_name || 'D'}
                                size="md"
                            />
                            <div>
                                <div className="font-medium">
                                    {selectedMatch.developer.full_name || selectedMatch.developer.github_username}
                                </div>
                                <div className="text-body-sm text-text-muted">
                                    {selectedMatch.match_score}% match for {job?.title}
                                </div>
                            </div>
                        </div>
                    )}
                    <Input
                        label="Subject"
                        value={contactSubject}
                        onChange={(e) => setContactSubject(e.target.value)}
                        placeholder="e.g., Exciting opportunity at..."
                    />
                    <div>
                        <label className="block text-body-sm font-medium mb-2">Message</label>
                        <textarea
                            className="w-full min-h-[150px] bg-background-surface border border-border rounded-lg px-4 py-3 text-text-primary placeholder:text-text-muted focus:outline-none focus:border-accent"
                            value={contactBody}
                            onChange={(e) => setContactBody(e.target.value)}
                            placeholder="Write a personalized message..."
                        />
                        <p className="text-body-sm text-text-muted mt-1">
                            Minimum 10 characters. Personalized messages get better responses!
                        </p>
                    </div>
                    <div className="flex justify-end gap-3">
                        <Button variant="ghost" onClick={() => setContactOpen(false)}>Cancel</Button>
                        <Button 
                            onClick={handleContact} 
                            isLoading={isSending}
                            disabled={!contactSubject || contactBody.length < 10}
                        >
                            <Mail className="h-4 w-4" />
                            Send Message
                        </Button>
                    </div>
                </div>
            </Modal>

            {/* Developer Profile Modal */}
            <Modal
                open={!!selectedMatch && !contactOpen}
                onOpenChange={() => setSelectedMatch(null)}
                title="Developer Profile"
                size="lg"
            >
                {selectedMatch && (
                    <div className="space-y-6">
                        <div className="flex items-center gap-4">
                            <Avatar
                                src={selectedMatch.developer.github_avatar_url}
                                fallback={selectedMatch.developer.full_name || 'D'}
                                size="xl"
                            />
                            <div>
                                <div className="flex items-center gap-2">
                                    <h3 className="text-h3">
                                        {selectedMatch.developer.full_name || selectedMatch.developer.github_username}
                                    </h3>
                                    {selectedMatch.is_mutual_interest && (
                                        <Badge variant="success">Mutual Match!</Badge>
                                    )}
                                </div>
                                {selectedMatch.developer.github_username && (
                                    <a
                                        href={`https://github.com/${selectedMatch.developer.github_username}`}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="flex items-center gap-1 text-text-secondary hover:text-accent"
                                    >
                                        <Github className="h-4 w-4" />
                                        @{selectedMatch.developer.github_username}
                                        <ExternalLink className="h-3 w-3" />
                                    </a>
                                )}
                            </div>
                        </div>

                        <div className="flex items-center justify-center">
                            <ScoreGauge score={selectedMatch.match_score} size="md" />
                        </div>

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

                        {selectedMatch.developer.bio && (
                            <p className="text-text-secondary">{selectedMatch.developer.bio}</p>
                        )}

                        {/* Salary expectations */}
                        {(selectedMatch.developer.expected_salary_min || selectedMatch.developer.expected_salary_max) && (
                            <div className="bg-background-surface rounded-lg p-4">
                                <h5 className="font-medium mb-2 flex items-center gap-2">
                                    <DollarSign className="h-4 w-4" />
                                    Salary Expectations
                                </h5>
                                <p className="text-text-secondary">
                                    {selectedMatch.developer.salary_currency || 'USD'}{' '}
                                    {selectedMatch.developer.expected_salary_min?.toLocaleString()}
                                    {selectedMatch.developer.expected_salary_max && 
                                        ` - ${selectedMatch.developer.expected_salary_max.toLocaleString()}`
                                    }
                                </p>
                            </div>
                        )}

                        <div className="grid md:grid-cols-2 gap-4">
                            <div>
                                <h5 className="font-medium mb-2 text-success">Matching Skills</h5>
                                <div className="flex flex-wrap gap-2">
                                    {selectedMatch.matching_skills.length > 0 ? (
                                        selectedMatch.matching_skills.map((skill) => (
                                            <Badge key={skill} variant="success">{skill}</Badge>
                                        ))
                                    ) : (
                                        <span className="text-text-muted text-body-sm">None identified</span>
                                    )}
                                </div>
                            </div>
                            <div>
                                <h5 className="font-medium mb-2 text-danger">Missing Skills</h5>
                                <div className="flex flex-wrap gap-2">
                                    {selectedMatch.missing_skills.length > 0 ? (
                                        selectedMatch.missing_skills.map((skill) => (
                                            <Badge key={skill} variant="danger">{skill}</Badge>
                                        ))
                                    ) : (
                                        <span className="text-text-muted text-body-sm">None - has all required skills!</span>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Relevant projects */}
                        {selectedMatch.relevant_projects && selectedMatch.relevant_projects.length > 0 && (
                            <div>
                                <h5 className="font-medium mb-3">Relevant Projects</h5>
                                <div className="space-y-2">
                                    {selectedMatch.relevant_projects.map((project) => (
                                        <a
                                            key={project.id}
                                            href={project.html_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="flex items-center justify-between p-3 border border-border rounded-lg hover:border-accent/50 transition-colors"
                                        >
                                            <div>
                                                <span className="font-medium">{project.name}</span>
                                                {project.description && (
                                                    <p className="text-body-sm text-text-muted line-clamp-1">
                                                        {project.description}
                                                    </p>
                                                )}
                                            </div>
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

                        {/* Action buttons for interested developers */}
                        {selectedMatch.developer_status === 'interested' && selectedMatch.company_status === 'pending' && (
                            <div className="flex gap-4 pt-4 border-t border-border">
                                <Button
                                    variant="secondary"
                                    className="flex-1 border-success text-success hover:bg-success/10"
                                    onClick={() => {
                                        handleAccept(selectedMatch)
                                        setSelectedMatch(null)
                                    }}
                                >
                                    <ThumbsUp className="h-4 w-4" />
                                    Accept
                                </Button>
                                <Button
                                    variant="secondary"
                                    className="flex-1 border-danger text-danger hover:bg-danger/10"
                                    onClick={() => {
                                        handleReject(selectedMatch)
                                        setSelectedMatch(null)
                                    }}
                                >
                                    <ThumbsDown className="h-4 w-4" />
                                    Reject
                                </Button>
                            </div>
                        )}

                        <div className="flex gap-4 pt-4 border-t border-border">
                            <Link to={`/company/developers/${selectedMatch.developer.id}`} className="flex-1">
                                <Button variant="secondary" className="w-full">
                                    <Eye className="h-4 w-4" />
                                    View Full Profile
                                </Button>
                            </Link>
                            {selectedMatch.company_status !== 'pending' && (
                                <Button
                                    className="flex-1"
                                    onClick={async () => {
                                        try {
                                            // Fetch company conversations to find the one for this match
                                            const conversations = await conversationsApi.getCompanyConversations({
                                                job_id: parseInt(jobId || '0'),
                                                include_closed: true,
                                            })
                                            // Find conversation with this developer
                                            const conversation = conversations.results.find(
                                                c => c.developer_id === selectedMatch.developer.id
                                            )
                                            if (conversation) {
                                                // Check if conversation is closed/terminal
                                                if (['rejected', 'hired', 'closed', 'archived'].includes(conversation.state)) {
                                                    // Don't navigate to closed conversations
                                                    return
                                                }
                                                navigate(`/company/conversations/${conversation.id}`)
                                            } else {
                                                // Create conversation if not exists
                                                const response = await conversationsApi.shortlistDeveloper({
                                                    job_id: parseInt(jobId || '0'),
                                                    developer_id: selectedMatch.developer.id,
                                                    intro_message: `Hi ${selectedMatch.developer.full_name || selectedMatch.developer.github_username}, let's discuss the ${job?.title || 'position'}.`
                                                })
                                                if (response.conversation_id) {
                                                    navigate(`/company/conversations/${response.conversation_id}`)
                                                }
                                            }
                                        } catch (error) {
                                            console.error('Failed to navigate to conversation', error)
                                        }
                                    }}
                                >
                                    <Mail className="h-4 w-4" />
                                    Contact Developer
                                </Button>
                            )}
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    )
}
