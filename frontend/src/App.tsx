import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import Layout from './components/Layout'
import Login from './pages/Login'
import Overview from './pages/Overview'
import Upload from './pages/Upload'
import History from './pages/History'
import AnalysisDetail from './pages/AnalysisDetail'
import Compare from './pages/Compare'
import Samples from './pages/Samples'

function PrivateRoute({ children }: { children: React.ReactNode }) {
    const { isAuthenticated, isLoading } = useAuth()

    if (isLoading) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
            </div>
        )
    }

    return isAuthenticated ? <>{children}</> : <Navigate to="/login" replace />
}

export default function App() {
    return (
        <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={
                <PrivateRoute>
                    <Layout />
                </PrivateRoute>
            }>
                <Route index element={<Navigate to="/overview" replace />} />
                <Route path="overview" element={<Overview />} />
                <Route path="upload" element={<Upload />} />
                <Route path="history" element={<History />} />
                <Route path="samples" element={<Samples />} />
                <Route path="analysis/:id" element={<AnalysisDetail />} />
                <Route path="compare" element={<Compare />} />
            </Route>
        </Routes>
    )
}
