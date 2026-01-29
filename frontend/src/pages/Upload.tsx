import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { samplesApi } from '../api/client'

export default function Upload() {
    const [file, setFile] = useState<File | null>(null)
    const [isDragging, setIsDragging] = useState(false)
    const [isUploading, setIsUploading] = useState(false)
    const [progress, setProgress] = useState(0)
    const [result, setResult] = useState<{ sample: unknown; analysis_run_id: string | null; is_new: boolean } | null>(null)
    const [error, setError] = useState('')
    const [showAdvanced, setShowAdvanced] = useState(false)
    const [analyze, setAnalyze] = useState(true)
    const navigate = useNavigate()

    const handleDragOver = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(true)
    }, [])

    const handleDragLeave = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(false)
    }, [])

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(false)
        const droppedFile = e.dataTransfer.files[0]
        if (droppedFile) {
            setFile(droppedFile)
            setResult(null)
            setError('')
        }
    }, [])

    const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
        const selectedFile = e.target.files?.[0]
        if (selectedFile) {
            setFile(selectedFile)
            setResult(null)
            setError('')
        }
    }

    const handleUpload = async () => {
        if (!file) return

        setIsUploading(true)
        setProgress(0)
        setError('')

        try {
            // Simulate progress (axios doesn't easily give upload progress with our setup)
            const progressInterval = setInterval(() => {
                setProgress(prev => Math.min(prev + 10, 90))
            }, 200)

            const response = await samplesApi.upload(file, analyze)

            clearInterval(progressInterval)
            setProgress(100)
            setResult(response.data)
        } catch (err: unknown) {
            const error = err as { response?: { data?: { detail?: string } } }
            setError(error.response?.data?.detail || 'Upload failed')
        } finally {
            setIsUploading(false)
        }
    }

    const formatSize = (bytes: number) => {
        if (bytes < 1024) return bytes + ' B'
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
        return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
    }

    return (
        <div className="max-w-2xl mx-auto space-y-6">
            <h1 className="text-2xl font-bold text-dark-900 dark:text-white">Upload Sample</h1>

            {/* Drop zone */}
            <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={`card border-2 border-dashed transition-all duration-200 ${isDragging
                        ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                        : 'border-dark-300 dark:border-dark-600 hover:border-primary-400'
                    }`}
            >
                <div className="p-12 text-center">
                    <div className="text-5xl mb-4">📤</div>
                    <p className="text-lg font-medium text-dark-700 dark:text-dark-300 mb-2">
                        Drag and drop a file here
                    </p>
                    <p className="text-sm text-dark-500 mb-4">or</p>
                    <label className="btn-primary cursor-pointer inline-block">
                        Choose File
                        <input
                            type="file"
                            onChange={handleFileSelect}
                            className="hidden"
                        />
                    </label>
                </div>
            </div>

            {/* Selected file info */}
            {file && (
                <div className="card p-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center">
                                📄
                            </div>
                            <div>
                                <p className="font-medium text-dark-900 dark:text-white">{file.name}</p>
                                <p className="text-sm text-dark-500">{formatSize(file.size)}</p>
                            </div>
                        </div>
                        <button
                            onClick={() => setFile(null)}
                            className="text-dark-400 hover:text-dark-600 p-2"
                        >
                            ✕
                        </button>
                    </div>
                </div>
            )}

            {/* Advanced options */}
            <div className="card">
                <button
                    onClick={() => setShowAdvanced(!showAdvanced)}
                    className="w-full p-4 flex items-center justify-between text-left"
                >
                    <span className="font-medium text-dark-700 dark:text-dark-300">Advanced Options</span>
                    <span className={`transition-transform ${showAdvanced ? 'rotate-180' : ''}`}>▼</span>
                </button>
                {showAdvanced && (
                    <div className="px-4 pb-4 space-y-4 border-t border-dark-200 dark:border-dark-700 pt-4">
                        <label className="flex items-center gap-3 cursor-pointer">
                            <input
                                type="checkbox"
                                checked={analyze}
                                onChange={(e) => setAnalyze(e.target.checked)}
                                className="w-4 h-4 rounded border-dark-300 text-primary-600 focus:ring-primary-500"
                            />
                            <span className="text-dark-700 dark:text-dark-300">Start analysis after upload</span>
                        </label>
                    </div>
                )}
            </div>

            {/* Upload button */}
            <button
                onClick={handleUpload}
                disabled={!file || isUploading}
                className="w-full btn-primary py-3 text-lg"
            >
                {isUploading ? 'Uploading...' : 'Upload Sample'}
            </button>

            {/* Progress bar */}
            {isUploading && (
                <div className="card p-4">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-sm text-dark-600 dark:text-dark-400">Uploading...</span>
                        <span className="text-sm font-medium text-dark-900 dark:text-white">{progress}%</span>
                    </div>
                    <div className="w-full bg-dark-200 dark:bg-dark-700 rounded-full h-2">
                        <div
                            className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${progress}%` }}
                        />
                    </div>
                </div>
            )}

            {/* Error message */}
            {error && (
                <div className="card p-4 bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800">
                    <p className="text-red-700 dark:text-red-400">{error}</p>
                </div>
            )}

            {/* Success result */}
            {result && (
                <div className="card p-6 bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800">
                    <div className="flex items-center gap-3 mb-4">
                        <span className="text-2xl">✅</span>
                        <div>
                            <p className="font-semibold text-green-800 dark:text-green-400">
                                Upload Successful!
                            </p>
                            <p className="text-sm text-green-600 dark:text-green-500">
                                {result.is_new ? 'New sample created' : 'Sample already exists (deduplicated)'}
                            </p>
                        </div>
                    </div>
                    {result.analysis_run_id && (
                        <button
                            onClick={() => navigate(`/analysis/${result.analysis_run_id}`)}
                            className="btn-primary"
                        >
                            View Analysis
                        </button>
                    )}
                </div>
            )}
        </div>
    )
}
