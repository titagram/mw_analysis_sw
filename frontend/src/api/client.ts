import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || '/api'

export const api = axios.create({
    baseURL: API_URL,
    headers: {
        'Content-Type': 'application/json',
    },
})

export function setAuthToken(token: string | null) {
    if (token) {
        api.defaults.headers.common['Authorization'] = `Bearer ${token}`
    } else {
        delete api.defaults.headers.common['Authorization']
    }
}

// Response interceptor for error handling
api.interceptors.response.use(
    response => response,
    error => {
        if (error.response?.status === 401) {
            localStorage.removeItem('token')
            window.location.href = '/login'
        }
        return Promise.reject(error)
    }
)

// API functions
export const authApi = {
    login: (email: string, password: string) =>
        api.post('/auth/login', { email, password }),
    me: () => api.get('/auth/me'),
}

export const samplesApi = {
    upload: (file: File, analyze = true) => {
        const formData = new FormData()
        formData.append('file', file)
        return api.post(`/samples/upload?analyze=${analyze}`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
        })
    },
    list: (params?: Record<string, unknown>) =>
        api.get('/samples', { params }),
    get: (id: string) => api.get(`/samples/${id}`),
    delete: (id: string) => api.delete(`/samples/${id}`),
}

export const analysesApi = {
    create: (sampleId: string, parameters?: Record<string, unknown>) =>
        api.post('/analyses', { sample_id: sampleId, parameters }),
    list: (params?: Record<string, unknown>) =>
        api.get('/analyses', { params }),
    get: (id: string) => api.get(`/analyses/${id}`),
    getMetrics: (id: string) => api.get(`/analyses/${id}/metrics`),
    cancel: (id: string) => api.post(`/analyses/${id}/cancel`),
    overview: () => api.get('/analyses/overview'),
}

export const compareApi = {
    compute: (analysisRunIds: string[]) =>
        api.post('/compare/compute', { analysis_run_ids: analysisRunIds }),
    create: (name: string, analysisRunIds: string[]) =>
        api.post('/compare', { name, analysis_run_ids: analysisRunIds }),
    get: (id: string) => api.get(`/compare/${id}`),
}
