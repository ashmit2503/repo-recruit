import { cn } from '@/utils'

interface SkeletonProps {
    className?: string
}

export function Skeleton({ className }: SkeletonProps) {
    return (
        <div
            className={cn(
                'bg-background-surface-hover rounded animate-pulse',
                className
            )}
        />
    )
}

export function SkeletonCard() {
    return (
        <div className="bg-background-surface border border-border rounded-xl p-6">
            <div className="flex items-center gap-4 mb-4">
                <Skeleton className="h-12 w-12 rounded-full" />
                <div className="flex-1">
                    <Skeleton className="h-5 w-1/3 mb-2" />
                    <Skeleton className="h-4 w-1/4" />
                </div>
            </div>
            <Skeleton className="h-4 w-full mb-2" />
            <Skeleton className="h-4 w-3/4 mb-4" />
            <div className="flex gap-2">
                <Skeleton className="h-6 w-16 rounded-md" />
                <Skeleton className="h-6 w-20 rounded-md" />
                <Skeleton className="h-6 w-14 rounded-md" />
            </div>
        </div>
    )
}

export function SkeletonList({ count = 3 }: { count?: number }) {
    return (
        <div className="space-y-4">
            {Array.from({ length: count }).map((_, i) => (
                <SkeletonCard key={i} />
            ))}
        </div>
    )
}

export function SkeletonProfile() {
    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="bg-background-surface border border-border rounded-xl p-6">
                <div className="flex items-center gap-6">
                    <Skeleton className="h-24 w-24 rounded-full" />
                    <div className="flex-1">
                        <Skeleton className="h-7 w-48 mb-2" />
                        <Skeleton className="h-5 w-32 mb-4" />
                        <Skeleton className="h-4 w-64" />
                    </div>
                </div>
            </div>

            {/* Score */}
            <div className="bg-background-surface border border-border rounded-xl p-6">
                <div className="flex items-center justify-center">
                    <Skeleton className="h-32 w-32 rounded-full" />
                </div>
            </div>

            {/* Skills */}
            <div className="bg-background-surface border border-border rounded-xl p-6">
                <Skeleton className="h-6 w-32 mb-4" />
                <div className="flex flex-wrap gap-2">
                    {Array.from({ length: 8 }).map((_, i) => (
                        <Skeleton key={i} className="h-8 w-24 rounded-md" />
                    ))}
                </div>
            </div>
        </div>
    )
}
