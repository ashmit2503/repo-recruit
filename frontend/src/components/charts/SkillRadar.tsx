import {
    ResponsiveContainer,
    RadarChart,
    PolarGrid,
    PolarAngleAxis,
    PolarRadiusAxis,
    Radar,
    Legend,
} from 'recharts'

interface SkillRadarProps {
    labels: string[]
    yourData: number[]
    averageData?: number[]
    showAverage?: boolean
}

export function SkillRadar({
    labels,
    yourData,
    averageData,
    showAverage = true,
}: SkillRadarProps) {
    // Guard against undefined or empty data
    if (!labels || labels.length === 0 || !yourData) {
        return (
            <div className="h-[350px] flex items-center justify-center text-text-muted">
                No skill data available
            </div>
        )
    }

    const data = labels.map((label, index) => ({
        skill: label,
        you: yourData[index] || 0,
        average: averageData?.[index] || 0,
    }))

    return (
        <ResponsiveContainer width="100%" height={350}>
            <RadarChart cx="50%" cy="50%" outerRadius="75%" data={data}>
                <PolarGrid
                    stroke="rgba(255,255,255,0.1)"
                    strokeDasharray="3 3"
                />
                <PolarAngleAxis
                    dataKey="skill"
                    tick={{ fill: '#9CA3AF', fontSize: 12 }}
                    tickLine={false}
                />
                <PolarRadiusAxis
                    angle={30}
                    domain={[0, 100]}
                    tick={{ fill: '#6B7280', fontSize: 10 }}
                    axisLine={false}
                />
                {showAverage && averageData && (
                    <Radar
                        name="Average"
                        dataKey="average"
                        stroke="#6B7280"
                        fill="#6B7280"
                        fillOpacity={0.2}
                    />
                )}
                <Radar
                    name="You"
                    dataKey="you"
                    stroke="#6366F1"
                    fill="#6366F1"
                    fillOpacity={0.4}
                />
                <Legend
                    wrapperStyle={{
                        color: '#9CA3AF',
                        fontSize: 12,
                    }}
                />
            </RadarChart>
        </ResponsiveContainer>
    )
}
