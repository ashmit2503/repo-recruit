import { HTMLAttributes, forwardRef } from 'react'
import { cn } from '@/utils'

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
    variant?: 'default' | 'primary' | 'success' | 'warning' | 'danger' | 'outline'
    size?: 'sm' | 'md'
}

const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
    ({ className, variant = 'default', size = 'md', ...props }, ref) => {
        const variants = {
            default: 'bg-background-surface-hover text-text-secondary',
            primary: 'bg-accent/20 text-accent-light',
            success: 'bg-success/20 text-success',
            warning: 'bg-warning/20 text-warning',
            danger: 'bg-danger/20 text-danger',
            outline: 'bg-transparent border border-border text-text-secondary',
        }

        const sizes = {
            sm: 'px-2 py-0.5 text-xs',
            md: 'px-3 py-1 text-sm',
        }

        return (
            <span
                ref={ref}
                className={cn(
                    'inline-flex items-center font-medium rounded-md',
                    variants[variant],
                    sizes[size],
                    className
                )}
                {...props}
            />
        )
    }
)

Badge.displayName = 'Badge'

export { Badge }
