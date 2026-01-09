import { Link } from 'react-router-dom'
import { ChevronRight, Trash2, Eye, EyeOff, RefreshCw } from 'lucide-react'
import { Card, Badge, Button } from '@/components/ui'
import { useCompanyJobs, useDeactivateJob, useDeleteJob, usePublishJob } from '@/hooks'
import { capitalizeFirst, cn } from '@/utils'

export default function CompanyJobs() {
    const { data: jobs, isLoading, refetch, isFetching } = useCompanyJobs()
    const deactivate = useDeactivateJob()
    const publish = usePublishJob()
    const remove = useDeleteJob()

    const handleDeactivate = (slug: string) => {
        if (!confirm('Unpublish this job?')) return
        deactivate.mutate(slug)
    }

    const handlePublish = (slug: string) => {
        if (!confirm('Publish this job? This will start matching it with developers.')) return
        publish.mutate(slug)
    }

    const handleDelete = (id: number) => {
        if (!confirm('Permanently delete this job?')) return
        remove.mutate(id)
    }

    const handleRefresh = () => {
        refetch()
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-h2">Jobs</h1>
                    <p className="text-text-secondary">All jobs you have posted</p>
                </div>
                <div className="flex items-center gap-2">
                    <Button variant="ghost" size="sm" onClick={handleRefresh} disabled={isFetching}>
                        <RefreshCw className={cn("h-4 w-4 mr-1", isFetching && "animate-spin")} />
                        Refresh
                    </Button>
                    <Link to="/company/jobs/new">
                        <Button>Post New Job</Button>
                    </Link>
                </div>
            </div>

            <Card>
                {isLoading ? (
                    <div className="space-y-3">
                        {[1, 2, 3].map((i) => (
                            <div key={i} className="h-16 bg-background-surface-hover rounded-lg animate-pulse" />
                        ))}
                    </div>
                ) : jobs && jobs.length > 0 ? (
                    <div className="space-y-3">
                        {jobs.map((job) => (
                            <div
                                key={job.id}
                                className="flex items-center justify-between p-3 border border-border rounded-lg hover:border-accent/50 transition-colors"
                            >
                                <div className="flex items-center gap-3">
                                    <div>
                                        <div className="flex items-center gap-2">
                                            <h4 className="font-medium">{job.title}</h4>
                                            {!job.is_active && (
                                                <Badge variant="outline" size="sm">Draft</Badge>
                                            )}
                                        </div>
                                        <div className="flex items-center gap-2 text-body-sm text-text-muted">
                                            <span>{capitalizeFirst(job.job_type.replace('_', ' '))}</span>
                                            <span>•</span>
                                            <span>{job.location}</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="flex items-center gap-3">
                                    {job.is_active && (
                                        <Link to={`/company/jobs/${job.id}/matches`} className="flex items-center gap-2">
                                            <Badge variant="primary" size="sm">Matches</Badge>
                                            <ChevronRight className="h-4 w-4 text-text-muted" />
                                        </Link>
                                    )}

                                    {job.is_active ? (
                                        <button
                                            className="p-2 rounded-md text-text-muted hover:text-text-primary"
                                            onClick={() => handleDeactivate(job.slug)}
                                            title="Unpublish"
                                        >
                                            <EyeOff className="h-4 w-4" />
                                        </button>
                                    ) : (
                                        <button
                                            className="p-2 rounded-md text-success hover:bg-success/10"
                                            onClick={() => handlePublish(job.slug)}
                                            title="Publish"
                                        >
                                            <Eye className="h-4 w-4" />
                                        </button>
                                    )}

                                    <button
                                        className="p-2 rounded-md text-danger hover:bg-danger/10"
                                        onClick={() => handleDelete(job.id)}
                                        title="Delete"
                                    >
                                        <Trash2 className="h-4 w-4" />
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-8">
                        <p className="text-text-secondary">No jobs posted yet</p>
                        <Link to="/company/jobs/new">
                            <Button size="sm">Post Your First Job</Button>
                        </Link>
                    </div>
                )}
            </Card>
        </div>
    )
}
