import { Link } from 'react-router-dom'
import {
    Briefcase, Users, Mail, TrendingUp, Plus,
    ChevronRight, Building2
} from 'lucide-react'
import { Button, Card, Badge } from '@/components/ui'
import { useCompanyJobs, useCompanyMatchStats, useMatchesByJob } from '@/hooks'
import { capitalizeFirst } from '@/utils'

export default function CompanyDashboard() {
    const { data: jobs, isLoading: jobsLoading } = useCompanyJobs()
    const { data: stats } = useCompanyMatchStats()
    const { data: jobsWithMatches } = useMatchesByJob()

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                    <h1 className="text-h2">Dashboard</h1>
                    <p className="text-text-secondary">Overview of your hiring activity</p>
                </div>
                <Link to="/company/jobs/new">
                    <Button>
                        <Plus className="h-4 w-4" />
                        Post New Job
                    </Button>
                </Link>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <Card padding="sm" className="text-center">
                    <div className="h-12 w-12 bg-accent/10 rounded-xl flex items-center justify-center mx-auto mb-3">
                        <Briefcase className="h-6 w-6 text-accent" />
                    </div>
                    <div className="text-h3 font-bold">{jobs?.length || 0}</div>
                    <div className="text-body-sm text-text-muted">Active Jobs</div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="h-12 w-12 bg-success/10 rounded-xl flex items-center justify-center mx-auto mb-3">
                        <Users className="h-6 w-6 text-success" />
                    </div>
                    <div className="text-h3 font-bold">{stats?.total_matches || 0}</div>
                    <div className="text-body-sm text-text-muted">Total Matches</div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="h-12 w-12 bg-warning/10 rounded-xl flex items-center justify-center mx-auto mb-3">
                        <Mail className="h-6 w-6 text-warning" />
                    </div>
                    <div className="text-h3 font-bold">{(stats?.contacted || 0) + (stats?.shortlisted || 0)}</div>
                    <div className="text-body-sm text-text-muted">Contacted</div>
                </Card>
                <Card padding="sm" className="text-center">
                    <div className="h-12 w-12 bg-accent/10 rounded-xl flex items-center justify-center mx-auto mb-3">
                        <TrendingUp className="h-6 w-6 text-accent" />
                    </div>
                    <div className="text-h3 font-bold">{stats?.response_rate || 0}%</div>
                    <div className="text-body-sm text-text-muted">Response Rate</div>
                </Card>
            </div>

            <div className="grid lg:grid-cols-2 gap-6">
                {/* Active Jobs */}
                <Card>
                    <div className="flex items-center justify-between mb-4">
                        <h3 className="text-h4">Active Jobs</h3>
                    </div>
                    {jobsLoading ? (
                        <div className="space-y-3">
                            {[1, 2, 3].map((i) => (
                                <div key={i} className="h-16 bg-background-surface-hover rounded-lg animate-pulse" />
                            ))}
                        </div>
                    ) : jobs && jobs.length > 0 ? (
                        <div className="space-y-3">
                            {jobs.slice(0, 5).map((job) => {
                                const jobStats = jobsWithMatches?.find(j => j.id === job.id)
                                const matchCount = jobStats?.match_count || 0
                                return (
                                    <Link
                                        key={job.id}
                                        to={`/company/jobs/${job.id}/matches`}
                                        className="flex items-center justify-between p-3 border border-border rounded-lg hover:border-accent/50 transition-colors"
                                    >
                                        <div>
                                            <h4 className="font-medium">{job.title}</h4>
                                            <div className="flex items-center gap-2 text-body-sm text-text-muted">
                                                <span>{capitalizeFirst(job.job_type.replace('_', ' '))}</span>
                                                <span>•</span>
                                                <span>{job.location}</span>
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-3">
                                            <div className="text-right">
                                                <Badge variant="primary" size="sm">{matchCount} matches</Badge>
                                            </div>
                                            <ChevronRight className="h-4 w-4 text-text-muted" />
                                        </div>
                                    </Link>
                                )
                            })}
                        </div>
                    ) : (
                        <div className="text-center py-8">
                            <div className="h-12 w-12 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-3">
                                <Briefcase className="h-6 w-6 text-text-muted" />
                            </div>
                            <p className="text-text-secondary mb-4">No active jobs yet</p>
                            <Link to="/company/jobs/new">
                                <Button size="sm">Post Your First Job</Button>
                            </Link>
                        </div>
                    )}
                </Card>

                {/* Recent Matches */}
                <Card>
                    <div className="flex items-center justify-between mb-4">
                        <h3 className="text-h4">Recent High-Quality Matches</h3>
                        <Link to="/company/search" className="text-body-sm text-accent hover:underline">
                            Search developers
                        </Link>
                    </div>
                    <div className="text-center py-8">
                        <div className="h-12 w-12 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-3">
                            <Users className="h-6 w-6 text-text-muted" />
                        </div>
                        <p className="text-text-secondary">
                            Matches will appear here once you post jobs
                        </p>
                    </div>
                </Card>
            </div>

            {/* Quick Actions */}
            <Card>
                <h3 className="text-h4 mb-4">Quick Actions</h3>
                <div className="grid sm:grid-cols-3 gap-4">
                    <Link
                        to="/company/jobs/new"
                        className="flex items-center gap-3 p-4 border border-border rounded-xl hover:border-accent/50 transition-colors"
                    >
                        <div className="h-10 w-10 bg-accent/10 rounded-xl flex items-center justify-center">
                            <Plus className="h-5 w-5 text-accent" />
                        </div>
                        <div>
                            <h4 className="font-medium">Post a Job</h4>
                            <p className="text-body-sm text-text-muted">Create a new job listing</p>
                        </div>
                    </Link>
                    <Link
                        to="/company/search"
                        className="flex items-center gap-3 p-4 border border-border rounded-xl hover:border-accent/50 transition-colors"
                    >
                        <div className="h-10 w-10 bg-success/10 rounded-xl flex items-center justify-center">
                            <Users className="h-5 w-5 text-success" />
                        </div>
                        <div>
                            <h4 className="font-medium">Search Developers</h4>
                            <p className="text-body-sm text-text-muted">Find talent by skills</p>
                        </div>
                    </Link>
                    <Link
                        to="/company/settings"
                        className="flex items-center gap-3 p-4 border border-border rounded-xl hover:border-accent/50 transition-colors"
                    >
                        <div className="h-10 w-10 bg-warning/10 rounded-xl flex items-center justify-center">
                            <Building2 className="h-5 w-5 text-warning" />
                        </div>
                        <div>
                            <h4 className="font-medium">Company Profile</h4>
                            <p className="text-body-sm text-text-muted">Update your company info</p>
                        </div>
                    </Link>
                </div>
            </Card>
        </div>
    )
}
