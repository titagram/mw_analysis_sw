import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { api, setAuthToken } from '../api/client'

interface User {
    id: string
    email: string
    role: 'admin' | 'researcher' | 'viewer'
    is_active: boolean
    created_at: string
    last_login_at: string | null
}

interface AuthContextType {
    user: User | null
    token: string | null
    isLoading: boolean
    login: (email: string, password: string) => Promise<void>
    logout: () => void
    isAuthenticated: boolean
    hasRole: (...roles: string[]) => boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [token, setToken] = useState<string | null>(() => localStorage.getItem('token'))
    const [isLoading, setIsLoading] = useState(true)

    useEffect(() => {
        if (token) {
            setAuthToken(token)
            fetchUser()
        } else {
            setIsLoading(false)
        }
    }, [])

    const fetchUser = async () => {
        try {
            const response = await api.get('/auth/me')
            setUser(response.data)
        } catch {
            logout()
        } finally {
            setIsLoading(false)
        }
    }

    const login = async (email: string, password: string) => {
        const response = await api.post('/auth/login', { email, password })
        const { access_token, user: userData } = response.data

        localStorage.setItem('token', access_token)
        setAuthToken(access_token)
        setToken(access_token)
        setUser(userData)
    }

    const logout = () => {
        localStorage.removeItem('token')
        setAuthToken(null)
        setToken(null)
        setUser(null)
    }

    const hasRole = (...roles: string[]) => {
        if (!user) return false
        return roles.includes(user.role)
    }

    return (
        <AuthContext.Provider value={{
            user,
            token,
            isLoading,
            login,
            logout,
            isAuthenticated: !!user,
            hasRole,
        }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const context = useContext(AuthContext)
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider')
    }
    return context
}
