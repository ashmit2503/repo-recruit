import { useParams, Link } from 'react-router-dom'
import {
    ArrowLeft, ExternalLink, Star, GitFork, Eye, Clock,
    CheckCircle, XCircle, FileText, TestTube, Settings2,
    TrendingUp, Shield, Code, Calendar, Tag, AlertCircle,
    Users, GitCommit, GitPullRequest, CircleDot,
    FolderTree, Zap, Award
} from 'lucide-react'
import { Button, Card, Badge, Spinner } from '@/components/ui'
import { ScoreGauge, LanguageBar } from '@/components/charts'
import { useRepository } from '@/hooks'
import { formatDate, formatRelativeTime, getScoreColor, getLanguageColor, formatNumber } from '@/utils'

export default function RepositoryDetail() {
    const { id } = useParams<{ id: string }>()
    const { data: repository, isLoading, error } = useRepository(Number(id))

    if (isLoading) {
        return (
            <div className="flex items-center justify-center py-20">
                <Spinner size="lg" />
            </div>
        )
    }

    if (error || !repository) {
        return (
            <div className="space-y-6">
                <Link to="/developer/repositories" className="inline-flex items-center gap-2 text-text-muted hover:text-text-primary">
                    <ArrowLeft className="h-4 w-4" />
                    Back to Repositories
                </Link>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-danger/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <AlertCircle className="h-8 w-8 text-danger" />
                    </div>
                    <h3 className="text-h4 mb-2">Repository Not Found</h3>
                    <p className="text-text-secondary mb-4">
                        {(error as Error)?.message || 'Unable to load repository details.'}
                    </p>
                    <Link to="/developer/repositories">
                        <Button variant="secondary">Back to Repositories</Button>
                    </Link>
                </Card>
            </div>
        )
    }

    const featureItems = [
        { label: 'README', present: repository.has_readme, icon: FileText },
        { label: 'Documentation', present: repository.has_docs, icon: FileText },
        { label: 'Wiki', present: repository.has_wiki, icon: FileText },
        { label: 'Tests', present: repository.has_tests, icon: TestTube },
        { label: 'CI/CD', present: repository.has_ci, icon: Settings2 },
        { label: 'License', present: repository.has_license, icon: Shield },
    ]

    const scoreBreakdown = [
        { label: 'Documentation', score: repository.documentation_score, icon: FileText, max: 30 },
        { label: 'Testing', score: repository.testing_score, icon: TestTube, max: 25 },
        { label: 'Activity', score: repository.activity_score, icon: TrendingUp, max: 20 },
        { label: 'Social Impact', score: repository.social_score, icon: Star, max: 15 },
        { label: 'Structure', score: repository.structure_score, icon: Code, max: 10 },
    ]

    const getOwnershipBadge = (level: string) => {
        const badges: Record<string, { variant: 'success' | 'warning' | 'primary' | 'default'; label: string }> = {
            'owner': { variant: 'success', label: 'Owner' },
            'maintainer': { variant: 'primary', label: 'Maintainer' },
            'contributor': { variant: 'warning', label: 'Contributor' },
            'minor_contributor': { variant: 'default', label: 'Minor Contributor' },
        }
        return badges[level] || { variant: 'default' as const, label: level }
    }

    // Check if contribution data has been analyzed
    const hasContributionData = repository.total_commits > 0 || repository.developer_commits > 0

    return (
        <div className="space-y-6">
            {/* Back Navigation */}
            <Link to="/developer/repositories" className="inline-flex items-center gap-2 text-text-muted hover:text-text-primary transition-colors">
                <ArrowLeft className="h-4 w-4" />
                Back to Repositories
            </Link>

            {/* Repository Header */}
            <Card>
                <div className="flex flex-col lg:flex-row lg:items-start gap-6">
                    <div className="flex-1">
                        <div className="flex items-center gap-3 flex-wrap mb-2">
                            <h1 className="text-h2">{repository.name}</h1>
                            {repository.is_featured && (
                                <Badge variant="warning">Featured</Badge>
                            )}
                            {repository.is_private && (
                                <Badge variant="default">Private</Badge>
                            )}
                            {repository.is_archived && (
                                <Badge variant="danger">Archived</Badge>
                            )}
                            {repository.is_fork && (
                                <Badge variant="default">Fork</Badge>
                            )}
                            {repository.ownership_level && repository.ownership_level !== 'unknown' && (
                                <Badge variant={getOwnershipBadge(repository.ownership_level).variant}>
                                    {getOwnershipBadge(repository.ownership_level).label}
                                </Badge>
                            )}
                        </div>

                        <p className="text-text-muted font-mono text-body-sm mb-3">{repository.full_name}</p>

                        {repository.description && (
                            <p className="text-text-secondary mb-4">{repository.description}</p>
                        )}

                        {/* Stats Row */}
                        <div className="flex flex-wrap items-center gap-4 text-body-sm text-text-muted">
                            {repository.primary_language && (
                                <span className="flex items-center gap-1">
                                    <span
                                        className="h-3 w-3 rounded-full"
                                        style={{ backgroundColor: getLanguageColor(repository.primary_language) }}
                                    />
                                    {repository.primary_language}
                                </span>
                            )}
                            <span className="flex items-center gap-1">
                                <Star className="h-4 w-4" />
                                {formatNumber(repository.stars)} stars
                            </span>
                            <span className="flex items-center gap-1">
                                <GitFork className="h-4 w-4" />
                                {formatNumber(repository.forks)} forks
                            </span>
                            <span className="flex items-center gap-1">
                                <Eye className="h-4 w-4" />
                                {formatNumber(repository.watchers)} watchers
                            </span>
                            <span className="flex items-center gap-1">
                                <Clock className="h-4 w-4" />
                                Updated {formatRelativeTime(repository.updated_at)}
                            </span>
                        </div>

                        {/* Detected Frameworks */}
                        {repository.detected_frameworks && repository.detected_frameworks.length > 0 && (
                            <div className="mt-4 flex flex-wrap gap-2">
                                {repository.detected_frameworks.map((framework) => (
                                    <Badge key={framework} variant="primary" size="sm">
                                        <Zap className="h-3 w-3 mr-1" />
                                        {framework}
                                    </Badge>
                                ))}
                            </div>
                        )}

                        {/* Topics */}
                        {repository.topics && repository.topics.length > 0 && (
                            <div className="mt-4 flex flex-wrap gap-2">
                                {repository.topics.map((topic) => (
                                    <Badge key={topic} variant="outline" size="sm">
                                        <Tag className="h-3 w-3 mr-1" />
                                        {topic}
                                    </Badge>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Actions */}
                    <div className="flex flex-col gap-2">
                        <a
                            href={repository.html_url}
                            target="_blank"
                            rel="noopener noreferrer"
                        >
                            <Button className="w-full">
                                <ExternalLink className="h-4 w-4" />
                                View on GitHub
                            </Button>
                        </a>
                        {repository.homepage && (
                            <a
                                href={repository.homepage}
                                target="_blank"
                                rel="noopener noreferrer"
                            >
                                <Button variant="secondary" className="w-full">
                                    <ExternalLink className="h-4 w-4" />
                                    Visit Homepage
                                </Button>
                            </a>
                        )}
                    </div>
                </div>
            </Card>

            {/* Quality Score Overview */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Main Score */}
                <Card className="flex flex-col items-center justify-center py-6">
                    <ScoreGauge score={repository.quality_score || 0} size="lg" />
                    <p className="text-h4 mt-4">Quality Score</p>
                    <p className="text-body-sm text-text-muted">
                        {repository.quality_score !== null
                            ? repository.quality_score >= 80 ? 'Excellent'
                                : repository.quality_score >= 60 ? 'Good'
                                    : repository.quality_score >= 40 ? 'Fair'
                                        : 'Needs Improvement'
                            : 'Not analyzed'}
                    </p>
                </Card>

                {/* Score Breakdown */}
                <Card className="lg:col-span-2">
                    <h3 className="text-h4 mb-4">Score Breakdown</h3>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        {scoreBreakdown.map(({ label, score, icon: Icon, max }) => (
                            <div key={label} className="flex items-center gap-3">
                                <div className="h-10 w-10 bg-accent/10 rounded-lg flex items-center justify-center shrink-0">
                                    <Icon className="h-5 w-5 text-accent" />
                                </div>
                                <div className="flex-1">
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="text-body-sm">{label}</span>
                                        <span className={`text-body-sm font-bold ${getScoreColor(score ? (score / max * 100) : 0)}`}>
                                            {score !== null ? `${score}/${max}` : 'N/A'}
                                        </span>
                                    </div>
                                    <div className="h-2 bg-background-surface-hover rounded-full overflow-hidden">
                                        <div
                                            className={`h-full rounded-full transition-all ${(score ? score / max * 100 : 0) >= 70 ? 'bg-success'
                                                : (score ? score / max * 100 : 0) >= 40 ? 'bg-warning'
                                                    : 'bg-danger'
                                                }`}
                                            style={{ width: `${score ? (score / max * 100) : 0}%` }}
                                        />
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </Card>
            </div>

            {/* Contribution Stats - Only show if data exists */}
            {hasContributionData && (
                <Card>
                    <h3 className="text-h4 mb-4 flex items-center gap-2">
                        <GitCommit className="h-5 w-5 text-accent" />
                        Contribution Metrics
                    </h3>
                    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
                        <div className="p-4 bg-background-surface-hover rounded-xl text-center">
                            <GitCommit className="h-6 w-6 text-accent mx-auto mb-2" />
                            <p className="text-h3 font-bold">{formatNumber(repository.total_commits)}</p>
                            <p className="text-body-sm text-text-muted">Total Commits</p>
                        </div>
                        <div className="p-4 bg-background-surface-hover rounded-xl text-center">
                            <GitCommit className="h-6 w-6 text-success mx-auto mb-2" />
                            <p className="text-h3 font-bold">{formatNumber(repository.developer_commits)}</p>
                            <p className="text-body-sm text-text-muted">Your Commits</p>
                        </div>
                        <div className="p-4 bg-background-surface-hover rounded-xl text-center">
                            <Award className="h-6 w-6 text-warning mx-auto mb-2" />
                            <p className="text-h3 font-bold">{repository.ownership_percentage.toFixed(1)}%</p>
                            <p className="text-body-sm text-text-muted">Ownership</p>
                        </div>
                        {repository.contributor_count > 0 && (
                            <div className="p-4 bg-background-surface-hover rounded-xl text-center">
                                <Users className="h-6 w-6 text-primary mx-auto mb-2" />
                                <p className="text-h3 font-bold">{repository.contributor_count}</p>
                                <p className="text-body-sm text-text-muted">Contributors</p>
                            </div>
                        )}
                        {repository.total_prs > 0 && (
                            <div className="p-4 bg-background-surface-hover rounded-xl text-center">
                                <GitPullRequest className="h-6 w-6 text-primary mx-auto mb-2" />
                                <p className="text-h3 font-bold">{repository.merged_prs}/{repository.total_prs}</p>
                                <p className="text-body-sm text-text-muted">Merged PRs</p>
                            </div>
                        )}
                        {repository.total_issues > 0 && (
                            <div className="p-4 bg-background-surface-hover rounded-xl text-center">
                                <CircleDot className="h-6 w-6 text-warning mx-auto mb-2" />
                                <p className="text-h3 font-bold">{repository.closed_issues}/{repository.total_issues}</p>
                                <p className="text-body-sm text-text-muted">Closed Issues</p>
                            </div>
                        )}
                    </div>
                </Card>
            )}

            {/* Language Distribution */}
            {repository.language_percentages && Object.keys(repository.language_percentages).length > 0 && (
                <Card>
                    <h3 className="text-h4 mb-4">Language Distribution</h3>
                    <LanguageBar languages={repository.language_percentages} maxBars={8} />
                </Card>
            )}

            {/* Repository Features */}
            <Card>
                <h3 className="text-h4 mb-4">Repository Features</h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
                    {featureItems.map(({ label, present }) => (
                        <div
                            key={label}
                            className={`p-4 rounded-xl border text-center transition-colors ${present
                                ? 'border-success/30 bg-success/5'
                                : 'border-border bg-background-surface'
                                }`}
                        >
                            <div className={`h-10 w-10 rounded-full mx-auto mb-2 flex items-center justify-center ${present ? 'bg-success/20' : 'bg-background-surface-hover'
                                }`}>
                                {present ? (
                                    <CheckCircle className="h-5 w-5 text-success" />
                                ) : (
                                    <XCircle className="h-5 w-5 text-text-muted" />
                                )}
                            </div>
                            <p className={`text-body-sm font-medium ${present ? 'text-success' : 'text-text-muted'}`}>
                                {label}
                            </p>
                        </div>
                    ))}
                </div>
            </Card>

            {/* CI Tools */}
            {repository.ci_tools && repository.ci_tools.length > 0 && (
                <Card>
                    <h3 className="text-h4 mb-4">CI/CD Tools</h3>
                    <div className="flex flex-wrap gap-2">
                        {repository.ci_tools.map((tool) => (
                            <Badge key={tool} variant="primary">
                                <Settings2 className="h-3 w-3 mr-1" />
                                {tool}
                            </Badge>
                        ))}
                    </div>
                </Card>
            )}

            {/* Detected Tools - Only show if exists */}
            {repository.detected_tools && repository.detected_tools.length > 0 && (
                <Card>
                    <h3 className="text-h4 mb-4">Detected Tools & Technologies</h3>
                    <div className="flex flex-wrap gap-2">
                        {repository.detected_tools.map((tool) => (
                            <Badge key={tool} variant="outline">
                                <Zap className="h-3 w-3 mr-1" />
                                {tool}
                            </Badge>
                        ))}
                    </div>
                </Card>
            )}

            {/* AI Summary */}
            {repository.ai_summary && (
                <Card>
                    <h3 className="text-h4 mb-4">AI Summary</h3>
                    <p className="text-text-secondary whitespace-pre-wrap">{repository.ai_summary}</p>
                </Card>
            )}

            {/* Metadata */}
            <Card>
                <h3 className="text-h4 mb-4">Repository Information</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    <div className="p-4 bg-background-surface-hover rounded-xl">
                        <p className="text-body-sm text-text-muted mb-1">Created</p>
                        <p className="font-medium flex items-center gap-2">
                            <Calendar className="h-4 w-4 text-accent" />
                            {formatDate(repository.created_at)}
                        </p>
                    </div>
                    <div className="p-4 bg-background-surface-hover rounded-xl">
                        <p className="text-body-sm text-text-muted mb-1">Last Push</p>
                        <p className="font-medium flex items-center gap-2">
                            <Clock className="h-4 w-4 text-accent" />
                            {formatRelativeTime(repository.pushed_at)}
                        </p>
                    </div>
                    <div className="p-4 bg-background-surface-hover rounded-xl">
                        <p className="text-body-sm text-text-muted mb-1">Size</p>
                        <p className="font-medium flex items-center gap-2">
                            <FolderTree className="h-4 w-4 text-accent" />
                            {repository.size_kb > 1024
                                ? `${(repository.size_kb / 1024).toFixed(1)} MB`
                                : `${repository.size_kb} KB`}
                        </p>
                    </div>
                    <div className="p-4 bg-background-surface-hover rounded-xl">
                        <p className="text-body-sm text-text-muted mb-1">Open Issues</p>
                        <p className="font-medium flex items-center gap-2">
                            <AlertCircle className="h-4 w-4 text-accent" />
                            {repository.open_issues}
                        </p>
                    </div>
                </div>

                {repository.license_name && (
                    <div className="mt-4 p-4 bg-background-surface-hover rounded-xl inline-flex items-center gap-2">
                        <Shield className="h-4 w-4 text-accent" />
                        <span className="text-body-sm text-text-muted">License:</span>
                        <span className="font-medium">{repository.license_name}</span>
                    </div>
                )}

                {repository.analyzed_at && (
                    <p className="text-body-sm text-text-muted mt-4">
                        Last analyzed: {formatDate(repository.analyzed_at)}
                    </p>
                )}
            </Card>
        </div>
    )
}
