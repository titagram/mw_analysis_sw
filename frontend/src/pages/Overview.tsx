import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { analysesApi } from '../api/client'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'

interface OverviewData {
    total_samples: number
    total_analyses: number
    analyses_by_status: Record<string, number>
    pe_samples: number
    non_pe_samples: number
    recent_analyses: Array<{
        id: string
        status: string
        sample_name: string | null
        created_at: string
        sample_sha256: string | null
    }>
}

const STATUS_COLORS: Record<string, string> = {
    done: '#10b981',
    queued: '#f59e0b',
    running: '#3b82f6',
    failed: '#ef4444',
    canceled: '#6b7280',
}

export default function Overview() {
    const [data, setData] = useState<OverviewData | null>(null)
    const [isLoading, setIsLoading] = useState(true)

    useEffect(() => {
        loadData()
    }, [])

    const loadData = async () => {
        try {
            const response = await analysesApi.overview()
            setData(response.data)
        } catch (error) {
            console.error('Failed to load overview:', error)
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

    if (!data) {
        return (
            <div className="text-center py-12 text-dark-500">
                Failed to load dashboard data
            </div>
        )
    }

    const statusData = Object.entries(data.analyses_by_status).map(([status, count]) => ({
        name: status,
        value: count,
        color: STATUS_COLORS[status] || '#6b7280',
    }))

    const sampleTypeData = [
        { name: 'PE Files', value: data.pe_samples, color: '#8b5cf6' },
        { name: 'Other', value: data.non_pe_samples, color: '#6b7280' },
    ]

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-dark-900 dark:text-white">Dashboard Overview</h1>

            {/* KPI Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <KPICard
                    title="Total Samples"
                    value={data.total_samples}
                    icon="📁"
                    color="primary"
                />
                <KPICard
                    title="Total Analyses"
                    value={data.total_analyses}
                    icon="🔬"
                    color="accent"
                />
                <KPICard
                    title="Completed"
                    value={data.analyses_by_status.done || 0}
                    icon="✅"
                    color="green"
                />
                <KPICard
                    title="Failed"
                    value={data.analyses_by_status.failed || 0}
                    icon="❌"
                    color="red"
                />
            </div>

            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Status Distribution */}
                <div className="card p-6">
                    <h2 className="text-lg font-semibold mb-4 text-dark-900 dark:text-white">Analysis Status</h2>
                    <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={statusData}>
                                <CartesianGrid strokeDasharray="3 3" className="stroke-dark-200 dark:stroke-dark-700" />
                                <XAxis dataKey="name" className="text-xs" />
                                <YAxis className="text-xs" />
                                <Tooltip
                                    contentStyle={{
                                        backgroundColor: 'var(--color-bg)',
                                        borderColor: 'var(--color-border)',
                                        borderRadius: '8px',
                                    }}
                                />
                                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                                    {statusData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                    ))}
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Sample Types */}
                <div className="card p-6">
                    <h2 className="text-lg font-semibold mb-4 text-dark-900 dark:text-white">Sample Types</h2>
                    <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                            <PieChart>
                                <Pie
                                    data={sampleTypeData}
                                    cx="50%"
                                    cy="50%"
                                    innerRadius={60}
                                    outerRadius={100}
                                    paddingAngle={2}
                                    dataKey="value"
                                    label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                                >
                                    {sampleTypeData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                    ))}
                                </Pie>
                                <Tooltip
                                    contentStyle={{
                                        backgroundColor: 'var(--color-bg)',
                                        borderColor: 'var(--color-border)',
                                        borderRadius: '8px',
                                    }}
                                />
                            </PieChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            </div>

            {/* Recent Analyses */}
            <div className="card">
                <div className="p-6 border-b border-dark-200 dark:border-dark-700">
                    <h2 className="text-lg font-semibold text-dark-900 dark:text-white">Recent Analyses</h2>
                </div>
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead className="bg-dark-50 dark:bg-dark-800">
                            <tr>
                                <th className="px-6 py-3 text-left text-xs font-medium text-dark-500 uppercase tracking-wider">File</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-dark-500 uppercase tracking-wider">Status</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-dark-500 uppercase tracking-wider">Date</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-dark-500 uppercase tracking-wider">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-dark-200 dark:divide-dark-700">
                            {data.recent_analyses.map(analysis => (
                                <tr key={analysis.id} className="hover:bg-dark-50 dark:hover:bg-dark-800/50 transition-colors">
                                    <td className="px-6 py-4 whitespace-nowrap">
                                        <div>
                                            <div className="text-sm font-medium text-dark-900 dark:text-white">
                                                {analysis.sample_name || 'Unknown'}
                                            </div>
                                            <div className="text-xs text-dark-500 font-mono">
                                                {analysis.sample_sha256?.slice(0, 16)}...
                                            </div>
                                        </div>
                                    </td>
                                    <td className="px-6 py-4 whitespace-nowrap">
                                        <StatusBadge status={analysis.status} />
                                    </td>
                                    <td className="px-6 py-4 whitespace-nowrap text-sm text-dark-500">
                                        {new Date(analysis.created_at).toLocaleString()}
                                    </td>
                                    <td className="px-6 py-4 whitespace-nowrap">
                                        <Link
                                            to={`/analysis/${analysis.id}`}
                                            className="text-primary-600 hover:text-primary-700 text-sm font-medium"
                                        >
                                            View Details
                                        </Link>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    )
}

function KPICard({ title, value, icon, color }: {
    title: string
    value: number
    icon: string
    color: 'primary' | 'accent' | 'green' | 'red'
}) {
    const colorClasses = {
        primary: 'from-primary-500 to-primary-600',
        accent: 'from-accent-500 to-accent-600',
        green: 'from-green-500 to-green-600',
        red: 'from-red-500 to-red-600',
    }

    return (
        <div className="card p-6">
            <div className="flex items-center justify-between">
                <div>
                    <p className="text-sm text-dark-500 dark:text-dark-400">{title}</p>
                    <p className="text-3xl font-bold text-dark-900 dark:text-white mt-1">{value}</p>
                </div>
                <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${colorClasses[color]} flex items-center justify-center text-2xl shadow-lg`}>
                    {icon}
                </div>
            </div>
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

    return (
        <span className={badges[status] || 'badge-neutral'}>
            {status}
        </span>
    )
}
