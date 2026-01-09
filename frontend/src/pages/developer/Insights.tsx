import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
    Award, Lightbulb, Target, Brain, Users, Github, RefreshCw, BarChart3
} from 'lucide-react'
import { Button, Card, SkeletonProfile } from '@/components/ui'
import { ScoreGauge, SkillRadar } from '@/components/charts'
import { useDeveloperIntelligenceSummary, useDeveloperRadarChart, useDeveloperProfile } from '@/hooks'
import { authApi } from '@/api'

export default function DeveloperInsights() {
    const { data: summary, isLoading: summaryLoading, error: summaryError } = useDeveloperIntelligenceSummary()
    const { data: radarData } = useDeveloperRadarChart()
    const { data: profile, isLoading: profileLoading, error: profileError } = useDeveloperProfile()
    const [isConnecting, setIsConnecting] = useState(false)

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

    // Show error state if API calls fail
    if (profileError || summaryError) {
        return (
            <div className="space-y-6">
                <div>
                    <h1 className="text-h2 mb-2">Insights & Analytics</h1>
                    <p className="text-text-secondary">Unable to load insights</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-danger/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <BarChart3 className="h-8 w-8 text-danger" />
                    </div>
                    <h3 className="text-h4 mb-2">Error Loading Data</h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-4">
                        {(profileError as Error)?.message || (summaryError as Error)?.message || 'An error occurred while loading your insights.'}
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
                    <h1 className="text-h2 mb-2">Insights & Analytics</h1>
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
                    <h1 className="text-h2 mb-2">Insights & Analytics</h1>
                    <p className="text-text-secondary">Analyzing your profile...</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <RefreshCw className="h-8 w-8 text-accent animate-spin" />
                    </div>
                    <h3 className="text-h4 mb-2">Generating Insights</h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-2">
                        We're analyzing your repositories to generate personalized insights about your coding skills and career.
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
                    <h1 className="text-h2 mb-2">Insights & Analytics</h1>
                    <p className="text-text-secondary">Complete your profile to see insights</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <BarChart3 className="h-8 w-8 text-accent" />
                    </div>
                    <h3 className="text-h4 mb-2">
                        {isGitHubConnected ? 'Analyze Your Profile' : 'Connect Your GitHub'}
                    </h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-6">
                        {isGitHubConnected
                            ? 'Analyze your GitHub profile to get personalized insights about your skills, strengths, and areas for improvement.'
                            : 'Connect your GitHub account and analyze your profile to unlock powerful analytics and career insights.'}
                    </p>
                    <div className="flex flex-col sm:flex-row gap-3 justify-center">
                        {!isGitHubConnected ? (
                            <>
                                <Button onClick={handleConnectGithub} isLoading={isConnecting}>
                                    <Github className="h-4 w-4" />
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

    if (summaryLoading) {
        return <SkeletonProfile />
    }

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-h2 mb-2">Insights & Analytics</h1>
                <p className="text-text-secondary">
                    Understand your strengths and find opportunities to improve
                </p>
            </div>

            {/* Score Dashboard */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <Card padding="sm" className="text-center">
                    <ScoreGauge
                        score={summary?.metrics?.overall_score || profile?.overall_score || 0}
                        size="sm"
                    />
                    <p className="text-body-sm text-text-muted mt-2">Overall Score</p>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-3xl font-bold text-accent mb-1">
                        {summary?.metrics?.percentile_rank || 0}%
                    </div>
                    <p className="text-body-sm text-text-muted">Percentile Rank</p>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-3xl font-bold mb-1">
                        {summary?.metrics?.analyzed_repositories || 0}
                    </div>
                    <p className="text-body-sm text-text-muted">Repos Analyzed</p>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="text-3xl font-bold text-success mb-1">
                        {summary?.top_skills?.length || 0}
                    </div>
                    <p className="text-body-sm text-text-muted">Verified Skills</p>
                </Card>
            </div>

            {/* Strengths & Improvements */}
            <div className="grid md:grid-cols-2 gap-6">
                {/* Strengths */}
                <Card>
                    <div className="flex items-center gap-2 mb-4">
                        <div className="h-10 w-10 bg-success/20 rounded-xl flex items-center justify-center">
                            <Award className="h-5 w-5 text-success" />
                        </div>
                        <h3 className="text-h4">Your Strengths</h3>
                    </div>
                    <div className="space-y-3">
                        {summary?.strengths && summary.strengths.length > 0 ? (
                            summary.strengths.map((strength, index) => (
                                <div
                                    key={index}
                                    className="flex items-start gap-3 p-3 bg-success/5 border border-success/20 rounded-lg"
                                >
                                    <span className="text-2xl">{strength.icon || '✨'}</span>
                                    <div>
                                        <h4 className="font-medium text-success">{strength.title}</h4>
                                        <p className="text-body-sm text-text-secondary">{strength.description}</p>
                                    </div>
                                </div>
                            ))
                        ) : (
                            <p className="text-text-muted text-center py-4">
                                Strengths will appear after analysis
                            </p>
                        )}
                    </div>
                </Card>

                {/* Quick Wins */}
                <Card>
                    <div className="flex items-center gap-2 mb-4">
                        <div className="h-10 w-10 bg-warning/20 rounded-xl flex items-center justify-center">
                            <Lightbulb className="h-5 w-5 text-warning" />
                        </div>
                        <h3 className="text-h4">Quick Wins</h3>
                    </div>
                    <div className="space-y-3">
                        {summary?.quick_wins && summary.quick_wins.length > 0 ? (
                            summary.quick_wins.map((win, index) => (
                                <div
                                    key={index}
                                    className="flex items-start gap-3 p-3 bg-warning/5 border border-warning/20 rounded-lg"
                                >
                                    <div className="h-8 w-8 bg-warning/20 rounded-full flex items-center justify-center shrink-0">
                                        <span className="text-warning font-bold text-sm">+{win.impact}</span>
                                    </div>
                                    <div>
                                        <h4 className="font-medium">{win.title}</h4>
                                        <p className="text-body-sm text-text-secondary">{win.description}</p>
                                        {win.action && (
                                            <p className="text-body-sm text-accent mt-1">{win.action}</p>
                                        )}
                                    </div>
                                </div>
                            ))
                        ) : (
                            <p className="text-text-muted text-center py-4">
                                Recommendations will appear after analysis
                            </p>
                        )}
                    </div>
                </Card>
            </div>

            {/* Skill Radar */}
            <Card>
                <div className="flex items-center gap-2 mb-4">
                    <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center">
                        <Brain className="h-5 w-5 text-accent" />
                    </div>
                    <h3 className="text-h4">Skill Analysis</h3>
                </div>
                {radarData ? (
                    <SkillRadar
                        labels={radarData.labels}
                        yourData={radarData.your_data}
                        averageData={radarData.average_data}
                        showAverage
                    />
                ) : (
                    <div className="h-[350px] flex items-center justify-center text-text-muted">
                        Skill analysis will appear after more data is collected
                    </div>
                )}
            </Card>

            {/* Top Skills */}
            <Card>
                <div className="flex items-center gap-2 mb-4">
                    <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center">
                        <Target className="h-5 w-5 text-accent" />
                    </div>
                    <h3 className="text-h4">Verified Skills</h3>
                </div>
                {summary?.top_skills && summary.top_skills.length > 0 ? (
                    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                        {summary.top_skills.map((skill) => (
                            <div
                                key={skill.id}
                                className="p-4 bg-background-surface-hover rounded-xl"
                            >
                                <div className="flex items-center justify-between mb-2">
                                    <span className="font-medium">{skill.name}</span>
                                    {skill.is_verified && (
                                        <span className="text-success">✓</span>
                                    )}
                                </div>
                                <div className="h-2 bg-background rounded-full overflow-hidden">
                                    <div
                                        className="h-full bg-accent rounded-full transition-all"
                                        style={{ width: `${skill.proficiency}%` }}
                                    />
                                </div>
                                <p className="text-caption text-text-muted mt-1">
                                    {skill.proficiency}% proficiency
                                </p>
                            </div>
                        ))}
                    </div>
                ) : (
                    <p className="text-text-muted text-center py-8">
                        Skills will be extracted from your repositories
                    </p>
                )}
            </Card>

            {/* Peer Comparison */}
            <Card>
                <div className="flex items-center gap-2 mb-6">
                    <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center">
                        <Users className="h-5 w-5 text-accent" />
                    </div>
                    <div>
                        <h3 className="text-h4">How You Compare</h3>
                        <p className="text-body-sm text-text-muted">Compared to other developers on the platform</p>
                    </div>
                </div>
                <div className="space-y-5">
                    {[
                        { label: 'Code Quality', value: profile?.overall_score || 0, avg: 65 },
                        { label: 'Repository Stars', value: Math.min(100, (profile?.total_stars || 0) / 10), avg: 30 },
                        { label: 'Test Coverage', value: 45, avg: 35 },
                        { label: 'Documentation', value: 60, avg: 40 },
                    ].map((metric) => (
                        <div key={metric.label}>
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-body-sm font-medium text-text-primary">{metric.label}</span>
                                <div className="flex items-center gap-4 text-body-sm">
                                    <span className={`font-mono ${Math.round(metric.value) >= metric.avg ? 'text-success' : 'text-warning'}`}>
                                        You: {Math.round(metric.value)}
                                    </span>
                                    <span className="text-text-muted font-mono">
                                        Avg: {metric.avg}
                                    </span>
                                </div>
                            </div>
                            <div className="relative h-3 bg-background-surface-hover rounded-full overflow-hidden">
                                {/* Average marker */}
                                <div
                                    className="absolute top-0 h-full w-0.5 bg-text-muted/50 z-10"
                                    style={{ left: `${metric.avg}%` }}
                                    title={`Average: ${metric.avg}`}
                                />
                                {/* Your value */}
                                <div
                                    className={`h-full rounded-full transition-all duration-500 ${Math.round(metric.value) >= metric.avg ? 'bg-success' : 'bg-warning'}`}
                                    style={{ width: `${Math.round(metric.value)}%` }}
                                />
                            </div>
                        </div>
                    ))}
                </div>
            </Card>
        </div>
    )
}
