import { cn } from '@/utils'
import { Loader2 } from 'lucide-react'

interface SpinnerProps {
    size?: 'sm' | 'md' | 'lg'
    className?: string
}

export function Spinner({ size = 'md', className }: SpinnerProps) {
    const sizes = {
        sm: 'h-4 w-4',
        md: 'h-8 w-8',
        lg: 'h-12 w-12',
    }

    return (
        <Loader2
            className={cn('animate-spin text-accent', sizes[size], className)}
        />
    )
}

interface LoadingOverlayProps {
    message?: string
}

export function LoadingOverlay({ message = 'Loading...' }: LoadingOverlayProps) {
    return (
        <div className="fixed inset-0 bg-background/80 backdrop-blur-sm flex flex-col items-center justify-center z-50">
            <Spinner size="lg" />
            <p className="mt-4 text-text-secondary">{message}</p>
        </div>
    )
}

interface LoadingStateProps {
    message?: string
    className?: string
}

export function LoadingState({ message = 'Loading...', className }: LoadingStateProps) {
    return (
        <div className={cn('flex flex-col items-center justify-center py-12', className)}>
            <Spinner size="lg" />
            <p className="mt-4 text-text-secondary">{message}</p>
        </div>
    )
}
