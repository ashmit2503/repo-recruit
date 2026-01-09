import { useEffect, useState } from 'react'
import { cn, getScoreColor } from '@/utils'

interface ScoreGaugeProps {
    score: number
    size?: 'sm' | 'md' | 'lg'
    label?: string
    showPercentile?: boolean
    percentile?: number
    animate?: boolean
    className?: string
}

export function ScoreGauge({
    score,
    size = 'md',
    label,
    showPercentile,
    percentile,
    animate = true,
    className,
}: ScoreGaugeProps) {
    const [displayScore, setDisplayScore] = useState(animate ? 0 : score)

    useEffect(() => {
        if (!animate) {
            setDisplayScore(score)
            return
        }

        const duration = 1000 // ms
        const steps = 60
        const increment = score / steps
        let current = 0

        const timer = setInterval(() => {
            current += increment
            if (current >= score) {
                setDisplayScore(score)
                clearInterval(timer)
            } else {
                setDisplayScore(Math.round(current))
            }
        }, duration / steps)

        return () => clearInterval(timer)
    }, [score, animate])

    const sizes = {
        sm: { outer: 80, stroke: 6, text: 'text-xl', label: 'text-xs' },
        md: { outer: 120, stroke: 8, text: 'text-4xl', label: 'text-sm' },
        lg: { outer: 160, stroke: 10, text: 'text-6xl', label: 'text-base' },
    }

    const { outer, stroke, text, label: labelSize } = sizes[size]
    const radius = (outer - stroke) / 2
    const circumference = 2 * Math.PI * radius
    const progress = (displayScore / 100) * circumference
    const offset = circumference - progress

    const colorClass = getScoreColor(displayScore)
    const strokeColor = displayScore >= 86
        ? '#6366F1'
        : displayScore >= 71
            ? '#10B981'
            : displayScore >= 41
                ? '#F59E0B'
                : '#EF4444'

    return (
        <div className={cn('flex flex-col items-center', className)}>
            <div className="relative" style={{ width: outer, height: outer }}>
                <svg
                    width={outer}
                    height={outer}
                    className="transform -rotate-90"
                >
                    {/* Background circle */}
                    <circle
                        cx={outer / 2}
                        cy={outer / 2}
                        r={radius}
                        fill="none"
                        stroke="currentColor"
                        strokeWidth={stroke}
                        className="text-background-surface-hover"
                    />
                    {/* Progress circle */}
                    <circle
                        cx={outer / 2}
                        cy={outer / 2}
                        r={radius}
                        fill="none"
                        stroke={strokeColor}
                        strokeWidth={stroke}
                        strokeDasharray={circumference}
                        strokeDashoffset={offset}
                        strokeLinecap="round"
                        className="transition-all duration-300"
                        style={{
                            filter: `drop-shadow(0 0 8px ${strokeColor}40)`,
                        }}
                    />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <span className={cn('font-bold', text, colorClass)}>
                        {displayScore}
                    </span>
                    {label && (
                        <span className={cn('text-text-muted', labelSize)}>{label}</span>
                    )}
                </div>
            </div>
            {showPercentile && percentile !== undefined && (
                <p className="mt-2 text-body-sm text-text-secondary">
                    Top <span className="font-semibold text-accent">{percentile}%</span> of developers
                </p>
            )}
        </div>
    )
}
