import { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { Search, Users, Star, MapPin, Github, Eye, RefreshCw } from 'lucide-react'
import { Button, Card, Badge, Avatar, Input, Select, SkeletonCard } from '@/components/ui'
import { ScoreGauge } from '@/components/charts'
import { useSearchDevelopers } from '@/hooks'
import { capitalizeFirst } from '@/utils'
import { Developer } from '@/types'

export default function SearchDevelopers() {
    const [searchQuery, setSearchQuery] = useState('')
    const [skillsFilter, setSkillsFilter] = useState<string[]>([])
    const [skillInput, setSkillInput] = useState('')
    const [experienceLevel, setExperienceLevel] = useState('')
    const [minScore, setMinScore] = useState('')

    // Fetch developers from API
    const { data, isLoading, error, refetch } = useSearchDevelopers({
        search: searchQuery || undefined,
        experience_level: experienceLevel || undefined,
        min_score: minScore ? parseInt(minScore) : undefined,
    })

    // Memoize developers array to prevent unnecessary re-renders
    const developers = useMemo(() => data?.results || [], [data?.results])

    // Client-side filter by skills (if needed - can also be done on backend)
    const filteredDevelopers = useMemo(() => {
        if (skillsFilter.length === 0) return developers

        return developers.filter(dev => {
            // Check if developer has primary_languages that match skills filter
            const devLanguages = Object.keys(dev.primary_languages || {}).map(l => l.toLowerCase())
            return skillsFilter.every(skill =>
                devLanguages.includes(skill.toLowerCase())
            )
        })
    }, [developers, skillsFilter])

    const addSkill = () => {
        if (skillInput && !skillsFilter.includes(skillInput)) {
            setSkillsFilter([...skillsFilter, skillInput])
            setSkillInput('')
        }
    }

    const removeSkill = (skill: string) => {
        setSkillsFilter(skillsFilter.filter(s => s !== skill))
    }

    // Extract skills from developer's primary languages for display
    const getDevSkills = (dev: Developer): string[] => {
        return Object.keys(dev.primary_languages || {})
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div>
                <h1 className="text-h2 mb-2">Search Developers</h1>
                <p className="text-text-secondary">Find developers who match your requirements</p>
            </div>

            {/* Search Bar */}
            <Card padding="sm">
                <div className="flex gap-4">
                    <div className="flex-1 relative">
                        <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-text-muted" />
                        <Input
                            placeholder="Search by name or username..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            className="pl-12"
                        />
                    </div>
                    <Button variant="secondary" onClick={() => refetch()}>
                        <RefreshCw className="h-4 w-4" />
                        Refresh
                    </Button>
                </div>
            </Card>

            {/* Filters */}
            <Card>
                <h3 className="text-h4 mb-4">Filter by Skills / Languages</h3>
                <div className="flex gap-2 mb-3">
                    <Input
                        placeholder="Add skill filter (e.g., Python, TypeScript)"
                        value={skillInput}
                        onChange={(e) => setSkillInput(e.target.value)}
                        onKeyDown={(e) => {
                            if (e.key === 'Enter') {
                                e.preventDefault()
                                addSkill()
                            }
                        }}
                        className="flex-1"
                    />
                    <Button onClick={addSkill}>Add</Button>
                </div>
                {skillsFilter.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-4">
                        {skillsFilter.map((skill) => (
                            <Badge
                                key={skill}
                                variant="primary"
                                className="cursor-pointer"
                                onClick={() => removeSkill(skill)}
                            >
                                {skill} ×
                            </Badge>
                        ))}
                        <Button variant="ghost" size="sm" onClick={() => setSkillsFilter([])}>
                            Clear all
                        </Button>
                    </div>
                )}

                <div className="grid md:grid-cols-3 gap-4">
                    <Select
                        label="Experience Level"
                        options={[
                            { value: '', label: 'Any Level' },
                            { value: 'junior', label: 'Junior' },
                            { value: 'mid', label: 'Mid-level' },
                            { value: 'senior', label: 'Senior' },
                            { value: 'lead', label: 'Lead' },
                        ]}
                        value={experienceLevel}
                        onValueChange={setExperienceLevel}
                    />
                    <Select
                        label="Min Score"
                        options={[
                            { value: '', label: 'Any Score' },
                            { value: '90', label: '90+' },
                            { value: '80', label: '80+' },
                            { value: '70', label: '70+' },
                            { value: '60', label: '60+' },
                        ]}
                        value={minScore}
                        onValueChange={setMinScore}
                    />
                </div>

                <p className="text-body-sm text-text-muted mt-4">
                    {filteredDevelopers.length} developers match your criteria
                </p>
            </Card>

            {/* Results */}
            {isLoading ? (
                <div className="space-y-4">
                    {[1, 2, 3].map((i) => (
                        <SkeletonCard key={i} />
                    ))}
                </div>
            ) : error ? (
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-danger/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <Users className="h-8 w-8 text-danger" />
                    </div>
                    <h3 className="text-h4 mb-2">Error Loading Developers</h3>
                    <p className="text-text-secondary mb-4">
                        {(error as Error)?.message || 'Failed to load developers'}
                    </p>
                    <Button variant="secondary" onClick={() => refetch()}>
                        <RefreshCw className="h-4 w-4" />
                        Try Again
                    </Button>
                </Card>
            ) : filteredDevelopers.length > 0 ? (
                <div className="space-y-4">
                    {filteredDevelopers.map((dev) => (
                        <Card key={dev.id} className="hover:border-accent/50 transition-colors">
                            <div className="flex flex-col lg:flex-row gap-6">
                                {/* Developer Info */}
                                <div className="flex items-start gap-4 flex-1">
                                    <Avatar
                                        src={dev.github_avatar_url}
                                        fallback={dev.full_name || dev.github_username || 'D'}
                                        size="lg"
                                    />
                                    <div>
                                        <h3 className="text-h4 mb-1">{dev.full_name || dev.github_username || 'Developer'}</h3>
                                        <div className="flex items-center gap-3 text-body-sm text-text-muted">
                                            {dev.github_username && (
                                                <span className="flex items-center gap-1 font-mono">
                                                    <Github className="h-4 w-4" />
                                                    @{dev.github_username}
                                                </span>
                                            )}
                                            {dev.location && (
                                                <span className="flex items-center gap-1">
                                                    <MapPin className="h-4 w-4" />
                                                    {dev.location}
                                                </span>
                                            )}
                                        </div>
                                        {dev.bio && (
                                            <p className="text-text-secondary mt-2 line-clamp-2">{dev.bio}</p>
                                        )}
                                        <div className="flex items-center gap-2 mt-3">
                                            {dev.experience_level && (
                                                <Badge variant="primary" size="sm">
                                                    {capitalizeFirst(dev.experience_level)}
                                                </Badge>
                                            )}
                                            <Badge variant="default" size="sm">
                                                {dev.total_repositories || 0} repos
                                            </Badge>
                                            <Badge variant="default" size="sm">
                                                <Star className="h-3 w-3 mr-1" />
                                                {dev.total_stars || 0}
                                            </Badge>
                                        </div>
                                    </div>
                                </div>

                                {/* Skills / Languages */}
                                <div className="flex-1">
                                    <p className="text-body-sm text-text-muted mb-2">Languages</p>
                                    <div className="flex flex-wrap gap-1">
                                        {getDevSkills(dev).slice(0, 6).map((skill) => (
                                            <Badge
                                                key={skill}
                                                variant={skillsFilter.map(s => s.toLowerCase()).includes(skill.toLowerCase()) ? 'success' : 'default'}
                                                size="sm"
                                            >
                                                {skill}
                                            </Badge>
                                        ))}
                                        {getDevSkills(dev).length > 6 && (
                                            <Badge variant="default" size="sm">
                                                +{getDevSkills(dev).length - 6}
                                            </Badge>
                                        )}
                                    </div>
                                </div>

                                {/* Score & Actions */}
                                <div className="flex lg:flex-col items-center gap-4">
                                    <ScoreGauge score={dev.overall_score || 0} size="sm" />
                                    <Link to={`/company/developers/${dev.id}`}>
                                        <Button size="sm">
                                            <Eye className="h-4 w-4" />
                                            View Profile
                                        </Button>
                                    </Link>
                                </div>
                            </div>
                        </Card>
                    ))}
                </div>
            ) : (
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-4">
                        <Users className="h-8 w-8 text-text-muted" />
                    </div>
                    <h3 className="text-h4 mb-2">No developers found</h3>
                    <p className="text-text-secondary mb-4">
                        {developers.length === 0
                            ? 'No developers are currently available. Check back later!'
                            : 'Try adjusting your search criteria'}
                    </p>
                    {(searchQuery || experienceLevel || minScore || skillsFilter.length > 0) && (
                        <Button variant="secondary" onClick={() => {
                            setSearchQuery('')
                            setSkillsFilter([])
                            setExperienceLevel('')
                            setMinScore('')
                        }}>
                            Clear Filters
                        </Button>
                    )}
                </Card>
            )}
        </div>
    )
}
