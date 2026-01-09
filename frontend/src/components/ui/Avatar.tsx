import * as AvatarPrimitive from '@radix-ui/react-avatar'
import { cn } from '@/utils'
import { User } from 'lucide-react'

interface AvatarProps {
    src?: string | null
    alt?: string
    fallback?: string
    size?: 'sm' | 'md' | 'lg' | 'xl'
    className?: string
}

export function Avatar({ src, alt, fallback, size = 'md', className }: AvatarProps) {
    const sizes = {
        sm: 'h-8 w-8',
        md: 'h-10 w-10',
        lg: 'h-16 w-16',
        xl: 'h-24 w-24',
    }

    const iconSizes = {
        sm: 'h-4 w-4',
        md: 'h-5 w-5',
        lg: 'h-8 w-8',
        xl: 'h-12 w-12',
    }

    const initials = fallback
        ? fallback.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
        : undefined

    return (
        <AvatarPrimitive.Root
            className={cn(
                'relative inline-flex shrink-0 overflow-hidden rounded-full',
                sizes[size],
                className
            )}
        >
            <AvatarPrimitive.Image
                src={src || undefined}
                alt={alt}
                className="aspect-square h-full w-full object-cover"
            />
            <AvatarPrimitive.Fallback
                className="flex h-full w-full items-center justify-center bg-background-surface-hover text-text-muted"
            >
                {initials || <User className={iconSizes[size]} />}
            </AvatarPrimitive.Fallback>
        </AvatarPrimitive.Root>
    )
}
