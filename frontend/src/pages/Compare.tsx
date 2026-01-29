import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { analysesApi, compareApi } from '../api/client'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

interface Analysis {
    id: string
    sample_name: string | null
    sample_sha256: string | null
    status: string
}

interface CompareResult {
    compatible: boolean
    block_sizes: number[]
    warning: string | null
    table: Array<{
        analysis_id: string
        sample_name: string
        sample_sha256: string | null
        entropy_avg: number | null
        entropy_max: number | null
        compressibility_ratio: number | null
        chi_square: number | null
        is_pe: boolean | null
        size_bytes: number | null
    }>
    entropy_series: Array<{
        analysis_id: string
        sample_name: string
        series: Array<{ offset: number; h: number; valid: boolean }>
    }>
}

const COLORS = ['#0ea5e9', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444']

export default function Compare() {
    const [searchParams] = useSearchParams()
    const [analyses, setAnalyses] = useState<Analysis[]>([])
    const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())
    const [result, setResult] = useState<CompareResult | null>(null)
    const [isLoading, setIsLoading] = useState(false)
    const [isComputing, setIsComputing] = useState(false)

    useEffect(() => {
        loadAnalyses()
        // Pre-select from URL params
        const urlIds = searchParams.get('ids')?.split(',').filter(Boolean)
        if (urlIds?.length) {
            setSelectedIds(new Set(urlIds))
        }
    }, [])

    useEffect(() => {
        const urlIds = searchParams.get('ids')?.split(',').filter(Boolean)
        if (urlIds?.length && urlIds.length >= 2) {
            computeComparison(urlIds)
        }
    }, [searchParams])

    const loadAnalyses = async () => {
        setIsLoading(true)
        try {
            const response = await analysesApi.list({ status: 'done', limit: 100 })
            setAnalyses(response.data.items)
        } catch (error) {
            console.error('Failed to load analyses:', error)
        } finally {
            setIsLoading(false)
        }
    }

    const toggleSelection = (id: string) => {
        const newSelected = new Set(selectedIds)
        if (newSelected.has(id)) {
            newSelected.delete(id)
        } else {
            newSelected.add(id)
        }
        setSelectedIds(newSelected)
    }

    const computeComparison = async (ids?: string[]) => {
        const idsToCompare = ids || Array.from(selectedIds)
        if (idsToCompare.length < 2) return

        setIsComputing(true)
        try {
            const response = await compareApi.compute(idsToCompare)
            setResult(response.data)
        } catch (error) {
            console.error('Failed to compute comparison:', error)
        } finally {
            setIsComputing(false)
        }
    }

    const mergedSeriesData = () => {
        if (!result?.entropy_series.length) return []

        const maxLength = Math.max(...result.entropy_series.map(s => s.series.length))
        const data: Array<Record<string, number | null>> = []

        for (let i = 0; i < maxLength; i++) {
            const point: Record<string, number | null> = {}
            result.entropy_series.forEach((s, idx) => {
                if (s.series[i]) {
                    point.offset = s.series[i].offset
                    point[`entropy_${idx}`] = s.series[i].valid ? s.series[i].h : null
                }
            })
            if (point.offset !== undefined) {
                data.push(point)
            }
        }
        return data
    }

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-dark-900 dark:text-white">Compare Analyses</h1>

            {/* Selection */}
            <div className="card p-4">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="font-medium text-dark-900 dark:text-white">
                        Select analyses to compare ({selectedIds.size} selected)
                    </h2>
                    <button
                        onClick={() => computeComparison()}
                        disabled={selectedIds.size < 2 || isComputing}
                        className="btn-primary"
                    >
                        {isComputing ? 'Computing...' : 'Compare'}
                    </button>
                </div>

                {isLoading ? (
                    <div className="p-8 text-center">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
                    </div>
                ) : (
                    <div className="max-h-64 overflow-y-auto space-y-2">
                        {analyses.map(analysis => (
                            <label
                                key={analysis.id}
                                className={`flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-colors ${selectedIds.has(analysis.id)
                                        ? 'bg-primary-50 dark:bg-primary-900/20 border border-primary-300 dark:border-primary-700'
                                        : 'bg-dark-50 dark:bg-dark-800 hover:bg-dark-100 dark:hover:bg-dark-700'
                                    }`}
                            >
                                <input
                                    type="checkbox"
                                    checked={selectedIds.has(analysis.id)}
                                    onChange={() => toggleSelection(analysis.id)}
                                    className="w-4 h-4 rounded border-dark-300 text-primary-600 focus:ring-primary-500"
                                />
                                <div className="flex-1">
                                    <span className="text-sm font-medium text-dark-900 dark:text-white">
                                        {analysis.sample_name || 'Unknown'}
                                    </span>
                                    <span className="text-xs text-dark-500 ml-2 font-mono">
                                        {analysis.sample_sha256?.slice(0, 12)}...
                                    </span>
                                </div>
                            </label>
                        ))}
                    </div>
                )}
            </div>

            {/* Results */}
            {result && (
                <>
                    {result.warning && (
                        <div className="card p-4 bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800">
                            <p className="text-yellow-700 dark:text-yellow-400">⚠️ {result.warning}</p>
                        </div>
                    )}

                    {/* Comparison Table */}
                    <div className="card overflow-hidden">
                        <div className="p-4 border-b border-dark-200 dark:border-dark-700">
                            <h2 className="font-medium text-dark-900 dark:text-white">Metrics Comparison</h2>
                        </div>
                        <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                                <thead className="bg-dark-50 dark:bg-dark-800">
                                    <tr>
                                        <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Sample</th>
                                        <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Entropy Avg</th>
                                        <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Entropy Max</th>
                                        <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Compression</th>
                                        <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Chi-Square</th>
                                        <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">PE</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-dark-200 dark:divide-dark-700">
                                    {result.table.map((row, i) => (
                                        <tr key={row.analysis_id}>
                                            <td className="px-4 py-2">
                                                <div className="flex items-center gap-2">
                                                    <div
                                                        className="w-3 h-3 rounded-full"
                                                        style={{ backgroundColor: COLORS[i % COLORS.length] }}
                                                    />
                                                    <span className="font-medium text-dark-900 dark:text-white">{row.sample_name}</span>
                                                </div>
                                            </td>
                                            <td className="px-4 py-2 text-dark-600 dark:text-dark-400">
                                                {row.entropy_avg?.toFixed(3) ?? 'N/A'}
                                            </td>
                                            <td className="px-4 py-2 text-dark-600 dark:text-dark-400">
                                                {row.entropy_max?.toFixed(3) ?? 'N/A'}
                                            </td>
                                            <td className="px-4 py-2 text-dark-600 dark:text-dark-400">
                                                {row.compressibility_ratio?.toFixed(3) ?? 'N/A'}
                                            </td>
                                            <td className="px-4 py-2 text-dark-600 dark:text-dark-400">
                                                {row.chi_square?.toFixed(2) ?? 'N/A'}
                                            </td>
                                            <td className="px-4 py-2">
                                                {row.is_pe ? <span className="badge-info">PE</span> : <span className="badge-neutral">No</span>}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>

                    {/* Entropy Overlay Chart */}
                    {result.compatible && result.entropy_series.length > 0 && (
                        <div className="card p-6">
                            <h2 className="font-medium text-dark-900 dark:text-white mb-4">Entropy Overlay</h2>
                            <div className="h-80">
                                <ResponsiveContainer width="100%" height="100%">
                                    <LineChart data={mergedSeriesData()}>
                                        <CartesianGrid strokeDasharray="3 3" className="stroke-dark-200 dark:stroke-dark-700" />
                                        <XAxis
                                            dataKey="offset"
                                            tickFormatter={(v) => `${(v / 1024).toFixed(0)}K`}
                                            className="text-xs"
                                        />
                                        <YAxis domain={[0, 8]} className="text-xs" />
                                        <Tooltip
                                            contentStyle={{
                                                backgroundColor: 'var(--color-bg)',
                                                borderColor: 'var(--color-border)',
                                                borderRadius: '8px',
                                            }}
                                        />
                                        <Legend />
                                        {result.entropy_series.map((s, i) => (
                                            <Line
                                                key={s.analysis_id}
                                                type="monotone"
                                                dataKey={`entropy_${i}`}
                                                name={s.sample_name}
                                                stroke={COLORS[i % COLORS.length]}
                                                strokeWidth={2}
                                                dot={false}
                                                connectNulls={false}
                                            />
                                        ))}
                                    </LineChart>
                                </ResponsiveContainer>
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    )
}
