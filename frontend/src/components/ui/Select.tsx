import * as SelectPrimitive from '@radix-ui/react-select'
import { Check, ChevronDown } from 'lucide-react'
import { cn } from '@/utils'

interface SelectOption {
    value: string
    label: string
}

interface SelectProps {
    options: SelectOption[]
    value?: string
    onValueChange: (value: string) => void
    placeholder?: string
    label?: string
    error?: string
    className?: string
}

export function Select({
    options,
    value,
    onValueChange,
    placeholder = 'Select...',
    label,
    error,
    className,
}: SelectProps) {
    return (
        <div className={cn('w-full', className)}>
            {label && (
                <label className="block text-body-sm font-medium text-text-primary mb-2">
                    {label}
                </label>
            )}
            <SelectPrimitive.Root value={value} onValueChange={onValueChange}>
                <SelectPrimitive.Trigger
                    className={cn(
                        'inline-flex items-center justify-between w-full',
                        'bg-background-surface border border-border rounded-lg px-4 py-3',
                        'text-text-primary focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent',
                        'transition-all duration-200',
                        error && 'border-danger focus:border-danger focus:ring-danger'
                    )}
                >
                    <SelectPrimitive.Value placeholder={placeholder} />
                    <SelectPrimitive.Icon>
                        <ChevronDown className="h-4 w-4 text-text-muted" />
                    </SelectPrimitive.Icon>
                </SelectPrimitive.Trigger>

                <SelectPrimitive.Portal>
                    <SelectPrimitive.Content
                        className={cn(
                            'relative z-50 min-w-[8rem] overflow-hidden',
                            'bg-background-surface border border-border rounded-xl shadow-xl',
                            'animate-fade-in'
                        )}
                        position="popper"
                        sideOffset={4}
                    >
                        <SelectPrimitive.Viewport className="p-1">
                            {options
                                .filter((option) => option.value !== '')
                                .map((option) => (
                                <SelectPrimitive.Item
                                    key={option.value}
                                    value={option.value}
                                    className={cn(
                                        'relative flex items-center px-3 py-2 rounded-lg cursor-pointer',
                                        'text-text-primary outline-none',
                                        'hover:bg-background-surface-hover focus:bg-background-surface-hover',
                                        'transition-colors'
                                    )}
                                >
                                    <SelectPrimitive.ItemText>{option.label}</SelectPrimitive.ItemText>
                                    <SelectPrimitive.ItemIndicator className="absolute right-2">
                                        <Check className="h-4 w-4 text-accent" />
                                    </SelectPrimitive.ItemIndicator>
                                </SelectPrimitive.Item>
                            ))}
                        </SelectPrimitive.Viewport>
                    </SelectPrimitive.Content>
                </SelectPrimitive.Portal>
            </SelectPrimitive.Root>
            {error && (
                <p className="mt-1.5 text-body-sm text-danger">{error}</p>
            )}
        </div>
    )
}
