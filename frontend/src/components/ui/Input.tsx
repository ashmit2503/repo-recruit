import { forwardRef, InputHTMLAttributes } from 'react'
import { cn } from '@/utils'

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
    label?: string
    error?: string
    helperText?: string
}

const Input = forwardRef<HTMLInputElement, InputProps>(
    ({ className, label, error, helperText, id, ...props }, ref) => {
        const inputId = id || label?.toLowerCase().replace(/\s/g, '-')

        return (
            <div className="w-full">
                {label && (
                    <label
                        htmlFor={inputId}
                        className="block text-body-sm font-medium text-text-primary mb-2"
                    >
                        {label}
                    </label>
                )}
                <input
                    ref={ref}
                    id={inputId}
                    className={cn(
                        'w-full bg-background-surface border border-border rounded-lg px-4 py-3',
                        'text-text-primary placeholder:text-text-muted',
                        'focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent',
                        'transition-all duration-200',
                        error && 'border-danger focus:border-danger focus:ring-danger',
                        className
                    )}
                    {...props}
                />
                {error && (
                    <p className="mt-1.5 text-body-sm text-danger">{error}</p>
                )}
                {helperText && !error && (
                    <p className="mt-1.5 text-body-sm text-text-muted">{helperText}</p>
                )}
            </div>
        )
    }
)

Input.displayName = 'Input'

export { Input }
