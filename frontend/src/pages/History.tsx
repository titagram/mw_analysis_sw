import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { analysesApi } from '../api/client'

interface Analysis {
    id: string
    status: string
    sample_name: string | null
    sample_sha256: string | null
    engine_version: string
    created_at: string
}

const STATUS_OPTIONS = ['', 'queued', 'running', 'done', 'failed', 'canceled']

export default function History() {
    const [analyses, setAnalyses] = useState<Analysis[]>([])
    const [total, setTotal] = useState(0)
    const [isLoading, setIsLoading] = useState(true)
    const [searchParams, setSearchParams] = useSearchParams()
    const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())

    const status = searchParams.get('status') || ''
    const page = parseInt(searchParams.get('page') || '1')
    const limit = 20

    useEffect(() => {
        loadData()
    }, [status, page])

    const loadData = async () => {
        setIsLoading(true)
        try {
            const params: Record<string, unknown> = { limit, offset: (page - 1) * limit }
            if (status) params.status = status
            const response = await analysesApi.list(params)
            setAnalyses(response.data.items)
            setTotal(response.data.total)
        } catch (error) {
            console.error('Failed to load analyses:', error)
        } finally {
            setIsLoading(false)
        }
    }

    const handleStatusChange = (newStatus: string) => {
        const params = new URLSearchParams(searchParams)
        if (newStatus) {
            params.set('status', newStatus)
        } else {
            params.delete('status')
        }
        params.set('page', '1')
        setSearchParams(params)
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

    const totalPages = Math.ceil(total / limit)

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-2xl font-bold text-dark-900 dark:text-white">Analysis History</h1>
                {selectedIds.size >= 2 && (
                    <Link
                        to={`/compare?ids=${Array.from(selectedIds).join(',')}`}
                        className="btn-primary"
                    >
                        Compare Selected ({selectedIds.size})
                    </Link>
                )}
            </div>

            {/* Filters */}
            <div className="card p-4 flex items-center gap-4">
                <label className="flex items-center gap-2">
                    <span className="text-sm text-dark-600 dark:text-dark-400">Status:</span>
                    <select
                        value={status}
                        onChange={(e) => handleStatusChange(e.target.value)}
                        className="input w-40"
                    >
                        <option value="">All</option>
                        {STATUS_OPTIONS.filter(s => s).map(s => (
                            <option key={s} value={s}>{s}</option>
                        ))}
                    </select>
                </label>
                <span className="text-sm text-dark-500">
                    {total} total analyses
                </span>
            </div>

            {/* Table */}
            <div className="card overflow-hidden">
                {isLoading ? (
                    <div className="p-12 text-center">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
                    </div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead className="bg-dark-50 dark:bg-dark-800">
                                <tr>
                                    <th className="px-4 py-3 w-10">
                                        <span className="sr-only">Select</span>
                                    </th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">File</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Status</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Engine</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Date</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-dark-200 dark:divide-dark-700">
                                {analyses.map(analysis => (
                                    <tr key={analysis.id} className="hover:bg-dark-50 dark:hover:bg-dark-800/50">
                                        <td className="px-4 py-3">
                                            <input
                                                type="checkbox"
                                                checked={selectedIds.has(analysis.id)}
                                                onChange={() => toggleSelection(analysis.id)}
                                                disabled={analysis.status !== 'done'}
                                                className="w-4 h-4 rounded border-dark-300 text-primary-600 focus:ring-primary-500 disabled:opacity-50"
                                            />
                                        </td>
                                        <td className="px-4 py-3">
                                            <div className="text-sm font-medium text-dark-900 dark:text-white">
                                                {analysis.sample_name || 'Unknown'}
                                            </div>
                                            <div className="text-xs text-dark-500 font-mono">
                                                {analysis.sample_sha256?.slice(0, 16)}...
                                            </div>
                                        </td>
                                        <td className="px-4 py-3">
                                            <StatusBadge status={analysis.status} />
                                        </td>
                                        <td className="px-4 py-3 text-sm text-dark-600 dark:text-dark-400">
                                            v{analysis.engine_version}
                                        </td>
                                        <td className="px-4 py-3 text-sm text-dark-600 dark:text-dark-400">
                                            {new Date(analysis.created_at).toLocaleString()}
                                        </td>
                                        <td className="px-4 py-3">
                                            <Link
                                                to={`/analysis/${analysis.id}`}
                                                className="text-primary-600 hover:text-primary-700 text-sm font-medium"
                                            >
                                                View
                                            </Link>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}

                {/* Pagination */}
                {totalPages > 1 && (
                    <div className="px-4 py-3 border-t border-dark-200 dark:border-dark-700 flex items-center justify-between">
                        <button
                            onClick={() => setSearchParams(p => { p.set('page', String(page - 1)); return p })}
                            disabled={page <= 1}
                            className="btn-secondary text-sm disabled:opacity-50"
                        >
                            Previous
                        </button>
                        <span className="text-sm text-dark-600 dark:text-dark-400">
                            Page {page} of {totalPages}
                        </span>
                        <button
                            onClick={() => setSearchParams(p => { p.set('page', String(page + 1)); return p })}
                            disabled={page >= totalPages}
                            className="btn-secondary text-sm disabled:opacity-50"
                        >
                            Next
                        </button>
                    </div>
                )}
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
    return <span className={badges[status] || 'badge-neutral'}>{status}</span>
}
