import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { samplesApi } from '../api/client'
import { useAuth } from '../context/AuthContext'

interface Sample {
    id: string
    sha256: string
    original_name: string | null
    mime_type: string | null
    size_bytes: number
    is_pe: boolean | null
    labels: Record<string, unknown>
    uploaded_at: string
}

export default function Samples() {
    const [samples, setSamples] = useState<Sample[]>([])
    const [total, setTotal] = useState(0)
    const [isLoading, setIsLoading] = useState(true)
    const [search, setSearch] = useState('')
    const [isPE, setIsPE] = useState<string>('')
    const { hasRole } = useAuth()

    useEffect(() => {
        loadData()
    }, [isPE])

    const loadData = async () => {
        setIsLoading(true)
        try {
            const params: Record<string, unknown> = { limit: 50 }
            if (search) params.q = search
            if (isPE === 'true') params.is_pe = true
            if (isPE === 'false') params.is_pe = false
            const response = await samplesApi.list(params)
            setSamples(response.data.items)
            setTotal(response.data.total)
        } catch (error) {
            console.error('Failed to load samples:', error)
        } finally {
            setIsLoading(false)
        }
    }

    const handleSearch = (e: React.FormEvent) => {
        e.preventDefault()
        loadData()
    }

    const handleDelete = async (id: string) => {
        if (!confirm('Are you sure you want to delete this sample?')) return
        try {
            await samplesApi.delete(id)
            loadData()
        } catch (error) {
            console.error('Failed to delete sample:', error)
        }
    }

    const formatSize = (bytes: number) => {
        if (bytes < 1024) return bytes + ' B'
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
        return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
    }

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-dark-900 dark:text-white">Samples</h1>

            {/* Filters */}
            <div className="card p-4 flex flex-wrap items-center gap-4">
                <form onSubmit={handleSearch} className="flex gap-2">
                    <input
                        type="text"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search by filename..."
                        className="input w-64"
                    />
                    <button type="submit" className="btn-primary">Search</button>
                </form>
                <select
                    value={isPE}
                    onChange={(e) => setIsPE(e.target.value)}
                    className="input w-32"
                >
                    <option value="">All Types</option>
                    <option value="true">PE Only</option>
                    <option value="false">Non-PE</option>
                </select>
                <span className="text-sm text-dark-500">{total} samples</span>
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
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">File</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">SHA-256</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Type</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Size</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Uploaded</th>
                                    <th className="px-4 py-3 text-left text-xs font-medium text-dark-500 uppercase">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-dark-200 dark:divide-dark-700">
                                {samples.map(sample => (
                                    <tr key={sample.id} className="hover:bg-dark-50 dark:hover:bg-dark-800/50">
                                        <td className="px-4 py-3 text-sm font-medium text-dark-900 dark:text-white">
                                            {sample.original_name || 'Unknown'}
                                        </td>
                                        <td className="px-4 py-3 text-xs text-dark-500 font-mono">
                                            {sample.sha256.slice(0, 16)}...
                                        </td>
                                        <td className="px-4 py-3">
                                            {sample.is_pe ? (
                                                <span className="badge-info">PE</span>
                                            ) : (
                                                <span className="badge-neutral">Binary</span>
                                            )}
                                        </td>
                                        <td className="px-4 py-3 text-sm text-dark-600 dark:text-dark-400">
                                            {formatSize(sample.size_bytes)}
                                        </td>
                                        <td className="px-4 py-3 text-sm text-dark-600 dark:text-dark-400">
                                            {new Date(sample.uploaded_at).toLocaleDateString()}
                                        </td>
                                        <td className="px-4 py-3 space-x-3">
                                            <Link
                                                to={`/history?sample_id=${sample.id}`}
                                                className="text-primary-600 hover:text-primary-700 text-sm font-medium"
                                            >
                                                Analyses
                                            </Link>
                                            {hasRole('admin') && (
                                                <button
                                                    onClick={() => handleDelete(sample.id)}
                                                    className="text-red-600 hover:text-red-700 text-sm font-medium"
                                                >
                                                    Delete
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    )
}
