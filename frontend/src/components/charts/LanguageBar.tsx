import { getLanguageColor } from '@/utils'

interface LanguageBarProps {
    languages: Record<string, number>
    showPercentage?: boolean
    maxBars?: number
}

export function LanguageBar({ languages, showPercentage = true, maxBars = 5 }: LanguageBarProps) {
    const sortedLanguages = Object.entries(languages)
        .sort(([, a], [, b]) => b - a)
        .slice(0, maxBars)

    const total = sortedLanguages.reduce((sum, [, value]) => sum + value, 0)

    return (
        <div className="space-y-3">
            {sortedLanguages.map(([language, value]) => {
                const percentage = total > 0 ? (value / total) * 100 : 0
                const color = getLanguageColor(language)

                return (
                    <div key={language} className="space-y-1">
                        <div className="flex items-center justify-between text-body-sm">
                            <div className="flex items-center gap-2">
                                <span
                                    className="h-3 w-3 rounded-full"
                                    style={{ backgroundColor: color }}
                                />
                                <span className="text-text-primary">{language}</span>
                            </div>
                            {showPercentage && (
                                <span className="text-text-muted">{percentage.toFixed(1)}%</span>
                            )}
                        </div>
                        <div className="h-2 bg-background-surface-hover rounded-full overflow-hidden">
                            <div
                                className="h-full rounded-full transition-all duration-500"
                                style={{
                                    width: `${percentage}%`,
                                    backgroundColor: color,
                                }}
                            />
                        </div>
                    </div>
                )
            })}
        </div>
    )
}
