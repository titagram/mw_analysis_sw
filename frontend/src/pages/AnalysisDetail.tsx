import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { analysesApi } from '../api/client'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine, BarChart, Bar } from 'recharts'

interface AnalysisData {
    id: string
    status: string
    sample_name: string | null
    sample_sha256: string | null
    engine_version: string
    parameters: Record<string, unknown>
    error_message: string | null
    created_at: string
    started_at: string | null
    finished_at: string | null
    metrics: {
        meta: { computed_at: string }
        file: { size_bytes: number; sha256: string }
        entropy: {
            avg: number
            max: number
            valid_blocks: number
            total_blocks: number
            pct_blocks_gt_avg_ref: number
            pct_blocks_gt_max_ref: number
            max_cluster_gt_max_ref_blocks: number
            thresholds: { avg_ref: number; max_ref: number }
            series: Array<{ offset: number; h: number; valid: boolean }>
        }
        byte_stats: {
            histogram_256: number[]
            chi_square_uniform: number
            ioc: number
            printable_ratio: number
            serial_correlation: number
        }
        compressibility: {
            algorithm: string
            compressed_size_bytes: number
            ratio: number
        }
        pe: {
            is_pe: boolean
            machine: string | null
            timestamp: number | null
            entrypoint_rva: number | null
            sections: Array<{ name: string; size: number; entropy_avg: number; entropy_max: number }>
            imports: { dll_count: number; function_count: number } | null
            overlay: { present: boolean; size_bytes: number } | null
        }
    } | null
}

const TABS = ['Summary', 'Entropy', 'Byte Stats', 'Compressibility', 'PE']

export default function AnalysisDetail() {
    const { id } = useParams<{ id: string }>()
    const [analysis, setAnalysis] = useState<AnalysisData | null>(null)
    const [isLoading, setIsLoading] = useState(true)
    const [activeTab, setActiveTab] = useState('Summary')

    useEffect(() => {
        if (id) loadData()
    }, [id])

    const loadData = async () => {
        try {
            const response = await analysesApi.get(id!)
            setAnalysis(response.data)
        } catch (error) {
            console.error('Failed to load analysis:', error)
        } finally {
            setIsLoading(false)
        }
    }

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
            </div>
        )
    }

    if (!analysis) {
        return <div className="text-center py-12 text-dark-500">Analysis not found</div>
    }

    const metrics = analysis.metrics

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="card p-6">
                <div className="flex items-start justify-between">
                    <div>
                        <h1 className="text-xl font-bold text-dark-900 dark:text-white">
                            {analysis.sample_name || 'Unknown File'}
                        </h1>
                        <p className="text-sm text-dark-500 font-mono mt-1">
                            {analysis.sample_sha256}
                        </p>
                    </div>
                    <StatusBadge status={analysis.status} />
                </div>
                <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                        <span className="text-dark-500">Engine:</span>
                        <span className="ml-2 text-dark-900 dark:text-white">v{analysis.engine_version}</span>
                    </div>
                    <div>
                        <span className="text-dark-500">Created:</span>
                        <span className="ml-2 text-dark-900 dark:text-white">{new Date(analysis.created_at).toLocaleString()}</span>
                    </div>
                    {metrics && (
                        <div>
                            <span className="text-dark-500">Size:</span>
                            <span className="ml-2 text-dark-900 dark:text-white">{formatSize(metrics.file.size_bytes)}</span>
                        </div>
                    )}
                </div>
                {analysis.error_message && (
                    <div className="mt-4 p-3 rounded-lg bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-400 text-sm">
                        <strong>Error:</strong> {analysis.error_message}
                    </div>
                )}
            </div>

            {/* Tabs */}
            {metrics && (
                <>
                    <div className="flex gap-1 border-b border-dark-200 dark:border-dark-700">
                        {TABS.filter(tab => tab !== 'PE' || metrics.pe.is_pe).map(tab => (
                            <button
                                key={tab}
                                onClick={() => setActiveTab(tab)}
                                className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${activeTab === tab
                                        ? 'border-primary-600 text-primary-600'
                                        : 'border-transparent text-dark-500 hover:text-dark-700 dark:hover:text-dark-300'
                                    }`}
                            >
                                {tab}
                            </button>
                        ))}
                    </div>

                    <div className="card p-6">
                        {activeTab === 'Summary' && <SummaryTab metrics={metrics} />}
                        {activeTab === 'Entropy' && <EntropyTab metrics={metrics} />}
                        {activeTab === 'Byte Stats' && <ByteStatsTab metrics={metrics} />}
                        {activeTab === 'Compressibility' && <CompressibilityTab metrics={metrics} />}
                        {activeTab === 'PE' && <PETab metrics={metrics} />}
                    </div>
                </>
            )}
        </div>
    )
}

function SummaryTab({ metrics }: { metrics: AnalysisData['metrics'] }) {
    if (!metrics) return null

    return (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            <MetricCard label="Entropy Avg" value={metrics.entropy.avg.toFixed(3)} />
            <MetricCard label="Entropy Max" value={metrics.entropy.max.toFixed(3)} />
            <MetricCard label="Valid Blocks" value={`${metrics.entropy.valid_blocks}/${metrics.entropy.total_blocks}`} />
            <MetricCard label="% > Avg Ref" value={`${(metrics.entropy.pct_blocks_gt_avg_ref * 100).toFixed(1)}%`} />
            <MetricCard label="% > Max Ref" value={`${(metrics.entropy.pct_blocks_gt_max_ref * 100).toFixed(1)}%`} />
            <MetricCard label="Compression Ratio" value={metrics.compressibility.ratio.toFixed(3)} />
            <MetricCard label="Chi-Square" value={metrics.byte_stats.chi_square_uniform.toFixed(2)} />
            <MetricCard label="IoC" value={metrics.byte_stats.ioc.toFixed(6)} />
            <MetricCard label="Printable %" value={`${(metrics.byte_stats.printable_ratio * 100).toFixed(1)}%`} />
            {metrics.pe.is_pe && (
                <>
                    <MetricCard label="PE Machine" value={metrics.pe.machine || 'N/A'} />
                    <MetricCard label="Sections" value={String(metrics.pe.sections.length)} />
                    {metrics.pe.imports && <MetricCard label="Imports" value={`${metrics.pe.imports.dll_count} DLLs`} />}
                </>
            )}
        </div>
    )
}

function EntropyTab({ metrics }: { metrics: AnalysisData['metrics'] }) {
    if (!metrics) return null

    const chartData = metrics.entropy.series.map(point => ({
        offset: point.offset,
        entropy: point.valid ? point.h : null,
    }))

    return (
        <div className="space-y-6">
            <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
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
                            formatter={(value: number) => [value?.toFixed(4), 'Entropy']}
                            labelFormatter={(offset) => `Offset: ${offset} (${(offset / 1024).toFixed(1)} KB)`}
                        />
                        <ReferenceLine y={metrics.entropy.thresholds.avg_ref} stroke="#f59e0b" strokeDasharray="5 5" label="Avg Ref" />
                        <ReferenceLine y={metrics.entropy.thresholds.max_ref} stroke="#ef4444" strokeDasharray="5 5" label="Max Ref" />
                        <Line
                            type="monotone"
                            dataKey="entropy"
                            stroke="#0ea5e9"
                            strokeWidth={2}
                            dot={false}
                            connectNulls={false}
                        />
                    </LineChart>
                </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-3 gap-4 text-sm">
                <div className="p-3 rounded-lg bg-dark-50 dark:bg-dark-800">
                    <span className="text-dark-500">Max Cluster &gt; Max Ref:</span>
                    <span className="ml-2 font-medium text-dark-900 dark:text-white">{metrics.entropy.max_cluster_gt_max_ref_blocks} blocks</span>
                </div>
            </div>
        </div>
    )
}

function ByteStatsTab({ metrics }: { metrics: AnalysisData['metrics'] }) {
    if (!metrics) return null

    const histogramData = metrics.byte_stats.histogram_256.map((count, byte) => ({
        byte,
        count,
    }))

    return (
        <div className="space-y-6">
            <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={histogramData}>
                        <CartesianGrid strokeDasharray="3 3" className="stroke-dark-200 dark:stroke-dark-700" />
                        <XAxis dataKey="byte" tickFormatter={(v) => v % 32 === 0 ? v : ''} className="text-xs" />
                        <YAxis className="text-xs" />
                        <Tooltip
                            contentStyle={{
                                backgroundColor: 'var(--color-bg)',
                                borderColor: 'var(--color-border)',
                                borderRadius: '8px',
                            }}
                            formatter={(value: number) => [value, 'Count']}
                            labelFormatter={(byte) => `Byte: 0x${byte.toString(16).padStart(2, '0').toUpperCase()}`}
                        />
                        <Bar dataKey="count" fill="#8b5cf6" />
                    </BarChart>
                </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <MetricCard label="Chi-Square" value={metrics.byte_stats.chi_square_uniform.toFixed(2)} />
                <MetricCard label="Index of Coincidence" value={metrics.byte_stats.ioc.toFixed(6)} />
                <MetricCard label="Printable Ratio" value={`${(metrics.byte_stats.printable_ratio * 100).toFixed(1)}%`} />
                <MetricCard label="Serial Correlation" value={metrics.byte_stats.serial_correlation.toFixed(6)} />
            </div>
        </div>
    )
}

function CompressibilityTab({ metrics }: { metrics: AnalysisData['metrics'] }) {
    if (!metrics) return null

    return (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <MetricCard label="Algorithm" value={metrics.compressibility.algorithm} />
            <MetricCard label="Original Size" value={formatSize(metrics.file.size_bytes)} />
            <MetricCard label="Compressed Size" value={formatSize(metrics.compressibility.compressed_size_bytes)} />
            <MetricCard label="Compression Ratio" value={metrics.compressibility.ratio.toFixed(4)} />
        </div>
    )
}

function PETab({ metrics }: { metrics: AnalysisData['metrics'] }) {
    if (!metrics || !metrics.pe.is_pe) return null

    return (
        <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <MetricCard label="Machine" value={metrics.pe.machine || 'N/A'} />
                <MetricCard label="Entry Point RVA" value={metrics.pe.entrypoint_rva ? `0x${metrics.pe.entrypoint_rva.toString(16)}` : 'N/A'} />
                {metrics.pe.timestamp && (
                    <MetricCard label="PE Timestamp" value={new Date(metrics.pe.timestamp * 1000).toLocaleDateString()} />
                )}
                {metrics.pe.overlay && (
                    <MetricCard label="Overlay" value={metrics.pe.overlay.present ? formatSize(metrics.pe.overlay.size_bytes) : 'None'} />
                )}
            </div>

            {metrics.pe.sections.length > 0 && (
                <div>
                    <h3 className="font-medium mb-3 text-dark-900 dark:text-white">Sections</h3>
                    <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                            <thead className="bg-dark-50 dark:bg-dark-800">
                                <tr>
                                    <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Name</th>
                                    <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Size</th>
                                    <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Entropy Avg</th>
                                    <th className="px-4 py-2 text-left text-xs font-medium text-dark-500 uppercase">Entropy Max</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-dark-200 dark:divide-dark-700">
                                {metrics.pe.sections.map((section, i) => (
                                    <tr key={i}>
                                        <td className="px-4 py-2 font-mono text-dark-900 dark:text-white">{section.name}</td>
                                        <td className="px-4 py-2 text-dark-600 dark:text-dark-400">{formatSize(section.size)}</td>
                                        <td className="px-4 py-2 text-dark-600 dark:text-dark-400">{section.entropy_avg.toFixed(3)}</td>
                                        <td className="px-4 py-2 text-dark-600 dark:text-dark-400">{section.entropy_max.toFixed(3)}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            )}

            {metrics.pe.imports && (
                <div className="grid grid-cols-2 gap-4">
                    <MetricCard label="DLL Count" value={String(metrics.pe.imports.dll_count)} />
                    <MetricCard label="Function Count" value={String(metrics.pe.imports.function_count)} />
                </div>
            )}
        </div>
    )
}

function MetricCard({ label, value }: { label: string; value: string }) {
    return (
        <div className="p-4 rounded-lg bg-dark-50 dark:bg-dark-800">
            <p className="text-xs text-dark-500 mb-1">{label}</p>
            <p className="font-semibold text-dark-900 dark:text-white">{value}</p>
        </div>
    )
}

function StatusBadge({ status }: { status: string }) {
    const badges: Record<string, string> = {
        done: 'badge-success',
        queued: 'badge-warning',
        running: 'badge-info',
        failed: 'badge-error',
        canceled: 'badge-neutral',
    }
    return <span className={badges[status] || 'badge-neutral'}>{status}</span>
}

function formatSize(bytes: number) {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
}
