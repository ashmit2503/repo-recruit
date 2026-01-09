import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, Star, GitFork, Eye, EyeOff, ExternalLink, RefreshCw, Github } from 'lucide-react'
import { Button, Card, Badge, Select } from '@/components/ui'
import { useAllRepositories, useSyncRepositories, useUpdateRepository, useDeveloperProfile } from '@/hooks'
import { formatRelativeTime, getScoreColor, getLanguageColor } from '@/utils'
import { RepositoryListItem } from '@/types'
import { authApi } from '@/api'

export default function DeveloperRepositories() {
    const [search, setSearch] = useState('')
    const [language, setLanguage] = useState<string>('')
    const [sort, setSort] = useState<string>('-quality_score')
    const [showHidden, setShowHidden] = useState(false)
    const [isConnecting, setIsConnecting] = useState(false)

    const { data: profile } = useDeveloperProfile()

    // Always fetch ALL repositories including hidden (for developer's own view)
    const { data: repositories, isLoading } = useAllRepositories({
        search: search || undefined,
        ordering: sort,
    })

    const { mutate: sync, isPending: isSyncing } = useSyncRepositories()
    const { mutate: updateRepo } = useUpdateRepository()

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
                    <h1 className="text-h2">Your Repositories</h1>
                    <p className="text-text-secondary">Analyzing your repositories...</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <RefreshCw className="h-8 w-8 text-accent animate-spin" />
                    </div>
                    <h3 className="text-h4 mb-2">Analysis in Progress</h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-2">
                        We're analyzing your GitHub repositories. This may take a few minutes depending on the number of repositories.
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
                                {completedRepos} of {totalRepos} repositories ({progressPercent}%)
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

    // Show connect GitHub state
    if (!profile?.is_github_connected) {
        return (
            <div className="space-y-6">
                <div>
                    <h1 className="text-h2">Your Repositories</h1>
                    <p className="text-text-secondary">Connect GitHub to see your repositories</p>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-accent/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <Github className="h-8 w-8 text-accent" />
                    </div>
                    <h3 className="text-h4 mb-2">Connect Your GitHub</h3>
                    <p className="text-text-secondary max-w-md mx-auto mb-6">
                        Connect your GitHub account to import and analyze your repositories.
                    </p>
                    <div className="flex flex-col sm:flex-row gap-3 justify-center">
                        <Button onClick={handleConnectGithub} isLoading={isConnecting}>
                            <Github className="h-4 w-4" />
                            Connect GitHub
                        </Button>
                        <Link to="/developer/settings">
                            <Button variant="ghost">
                                Go to Settings
                            </Button>
                        </Link>
                    </div>
                </Card>
            </div>
        )
    }

    // Filter repositories based on showHidden and language
    const filteredRepos = repositories?.filter(repo => {
        // Filter by hidden state
        if (!showHidden && repo.is_hidden) return false
        // Filter by language
        if (language && repo.primary_language !== language) return false
        return true
    })

    // Get unique languages for filter
    const languages = repositories
        ? [...new Set(repositories.map(r => r.primary_language).filter(Boolean))]
        : []

    const toggleFeatured = (repo: RepositoryListItem, e: React.MouseEvent) => {
        e.stopPropagation()
        updateRepo({ id: repo.id, data: { is_featured: !repo.is_featured } })
    }

    const toggleHidden = (repo: RepositoryListItem, e: React.MouseEvent) => {
        e.stopPropagation()
        updateRepo({ id: repo.id, data: { is_hidden: !repo.is_hidden } })
    }

    return (
        <div className="space-y-6" >
            {/* Header */}
            < div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4" >
                <div>
                    <h1 className="text-h2">Your Repositories</h1>
                    <p className="text-text-secondary">
                        {profile?.total_repositories || repositories?.length || 0} repositories analyzed
                    </p>
                </div>
                <Button onClick={() => sync()} isLoading={isSyncing}>
                    <RefreshCw className="h-4 w-4" />
                    Sync from GitHub
                </Button>
            </div >

            {/* Filters */}
            < Card padding="sm" >
                <div className="flex flex-col md:flex-row gap-4">
                    {/* Search */}
                    <div className="flex-1 relative">
                        <Search className="absolute left-3 top-[50%] -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none z-10" />
                        <input
                            type="text"
                            placeholder="Search repositories..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="w-full bg-background-surface border border-border rounded-lg pl-10 pr-4 py-3 text-text-primary placeholder:text-text-muted focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent transition-all duration-200"
                        />
                    </div>

                    {/* Language filter */}
                    <Select
                        options={[
                            { value: 'all', label: 'All Languages' },
                            ...languages.map(lang => ({ value: lang as string, label: lang as string })),
                        ]}
                        value={language || 'all'}
                        onValueChange={(val) => setLanguage(val === 'all' ? '' : val)}
                        placeholder="Language"
                        className="w-full md:w-48"
                    />

                    {/* Sort */}
                    <Select
                        options={[
                            { value: '-quality_score', label: 'Quality (High to Low)' },
                            { value: 'quality_score', label: 'Quality (Low to High)' },
                            { value: '-stars', label: 'Stars (High to Low)' },
                            { value: '-updated_at', label: 'Recently Updated' },
                            { value: 'name', label: 'Name (A-Z)' },
                        ]}
                        value={sort}
                        onValueChange={setSort}
                        placeholder="Sort by"
                        className="w-full md:w-48"
                    />

                    {/* Show hidden toggle */}
                    <Button
                        variant={showHidden ? 'secondary' : 'ghost'}
                        size="sm"
                        onClick={() => setShowHidden(!showHidden)}
                        className="shrink-0"
                    >
                        {showHidden ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                        {showHidden ? 'Showing Hidden' : 'Show Hidden'}
                    </Button>
                </div>
            </Card >

            {/* Repository List */}
            {
                isLoading ? (
                    <div className="space-y-4">
                        {[1, 2, 3].map((i) => (
                            <Card key={i} className="animate-pulse">
                                <div className="h-6 w-48 bg-background-surface-hover rounded mb-2" />
                                <div className="h-4 w-full bg-background-surface-hover rounded mb-4" />
                                <div className="flex gap-4">
                                    <div className="h-6 w-16 bg-background-surface-hover rounded" />
                                    <div className="h-6 w-16 bg-background-surface-hover rounded" />
                                </div>
                            </Card>
                        ))}
                    </div>
                ) : filteredRepos && filteredRepos.length > 0 ? (
                    <div className="space-y-4">
                        {filteredRepos.map((repo) => (
                            <Card
                                key={repo.id}
                                className={`cursor-pointer hover:border-accent/50 transition-colors ${repo.is_hidden ? 'opacity-60' : ''}`}
                                onClick={() => window.location.href = `/developer/repositories/${repo.id}`}
                            >
                                <div className="flex flex-col lg:flex-row lg:items-start gap-4">
                                    {/* Main content */}
                                    <div className="flex-1">
                                        <div className="flex items-start justify-between gap-4">
                                            <div>
                                                <div className="flex items-center gap-2 mb-1">
                                                    <a
                                                        href={repo.html_url}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                        className="text-h4 hover:text-accent flex items-center gap-1"
                                                    >
                                                        {repo.name}
                                                        <ExternalLink className="h-4 w-4" />
                                                    </a>
                                                    {repo.is_featured && (
                                                        <Badge variant="warning" size="sm">Featured</Badge>
                                                    )}
                                                    {repo.is_hidden && (
                                                        <Badge variant="default" size="sm">Hidden</Badge>
                                                    )}
                                                </div>
                                                {repo.description && (
                                                    <p className="text-text-secondary line-clamp-2 max-w-2xl">
                                                        {repo.description}
                                                    </p>
                                                )}
                                            </div>

                                            {/* Quality Score */}
                                            {repo.quality_score !== null && (
                                                <div className="shrink-0 text-center">
                                                    <div className={`text-2xl font-bold ${getScoreColor(repo.quality_score)}`}>
                                                        {repo.quality_score}
                                                    </div>
                                                    <div className="text-caption text-text-muted">Quality</div>
                                                </div>
                                            )}
                                        </div>

                                        {/* Stats row */}
                                        <div className="flex flex-wrap items-center gap-4 mt-4 text-body-sm">
                                            {repo.primary_language && (
                                                <span className="flex items-center gap-1">
                                                    <span
                                                        className="h-3 w-3 rounded-full"
                                                        style={{ backgroundColor: getLanguageColor(repo.primary_language) }}
                                                    />
                                                    {repo.primary_language}
                                                </span>
                                            )}
                                            <span className="flex items-center gap-1 text-text-muted">
                                                <Star className="h-4 w-4" />
                                                {repo.stars}
                                            </span>
                                            <span className="flex items-center gap-1 text-text-muted">
                                                <GitFork className="h-4 w-4" />
                                                {repo.forks}
                                            </span>
                                            <span className="text-text-muted">
                                                Updated {formatRelativeTime(repo.updated_at)}
                                            </span>
                                        </div>
                                    </div>

                                    {/* Actions */}
                                    <div className="flex lg:flex-col gap-2 shrink-0">
                                        <Button
                                            variant={repo.is_featured ? 'secondary' : 'ghost'}
                                            size="sm"
                                            onClick={(e) => toggleFeatured(repo, e)}
                                        >
                                            <Star className={`h-4 w-4 ${repo.is_featured ? 'fill-current' : ''}`} />
                                            {repo.is_featured ? 'Featured' : 'Feature'}
                                        </Button>
                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            onClick={(e) => toggleHidden(repo, e)}
                                        >
                                            {repo.is_hidden ? (
                                                <>
                                                    <Eye className="h-4 w-4" />
                                                    Show
                                                </>
                                            ) : (
                                                <>
                                                    <EyeOff className="h-4 w-4" />
                                                    Hide
                                                </>
                                            )}
                                        </Button>
                                    </div>
                                </div>
                            </Card>
                        ))}
                    </div>
                ) : (
                    <Card className="text-center py-12">
                        <div className="h-16 w-16 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-4">
                            <Search className="h-8 w-8 text-text-muted" />
                        </div>
                        <h3 className="text-h4 mb-2">No repositories found</h3>
                        <p className="text-text-secondary mb-4">
                            {search || language
                                ? 'Try adjusting your filters'
                                : 'Sync your GitHub account to import your repositories'}
                        </p>
                        {!(search || language) && (
                            <Button onClick={() => sync()} isLoading={isSyncing}>
                                <RefreshCw className="h-4 w-4 mr-2" />
                                Sync from GitHub
                            </Button>
                        )}
                        {(search || language) && (
                            <Button variant="secondary" onClick={() => { setSearch(''); setLanguage(''); }}>
                                Clear Filters
                            </Button>
                        )}
                    </Card>
                )
            }
        </div >
    )
}
