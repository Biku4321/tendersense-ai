import axios from 'axios'
import { useAuthStore } from '../store/useTenderStore'

const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const client = axios.create({ baseURL: BASE, timeout: 120000 })

// Inject auth token
client.interceptors.request.use(cfg => {
  const token = useAuthStore.getState().accessToken
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

// Auto-logout on 401
client.interceptors.response.use(r => r, err => {
  if (err.response?.status === 401) {
    useAuthStore.getState().logout()
    window.location.href = '/login'
  }
  return Promise.reject(err)
})

// Auth
export const login    = (email, password) => client.post('/auth/login', { email, password })
export const register = (data)            => client.post('/auth/register', data)
export const getMe    = ()                => client.get('/auth/me')

// Dashboard
export const getDashboardStats  = () => client.get('/dashboard/stats')
export const getDetailedHealth  = () => client.get('/dashboard/health-detailed')

// Tender
export const uploadTender = file => {
  const form = new FormData()
  form.append('file', file)
  return client.post('/tender/upload', form)
}
export const getTender   = id => client.get(`/tender/${id}`)
export const listTenders = ()  => client.get('/tender/')

// Bidder
export const uploadBidder = (name, tenderId, files) => {
  const form = new FormData()
  form.append('bidder_name', name)
  form.append('tender_id', tenderId)
  files.forEach(f => form.append('files', f))
  return client.post('/bidder/upload', form)
}
export const getBidder = id => client.get(`/bidder/${id}`)

// Evaluation
export const runEvaluation      = (tenderId, bidderIds) => client.post('/evaluate/', { tender_id: tenderId, bidder_ids: bidderIds })
export const runEvaluationAsync = (tenderId, bidderIds) => client.post('/evaluate/async', { tender_id: tenderId, bidder_ids: bidderIds })
export const getTaskStatus      = taskId => client.get(`/tasks/${taskId}/status`)
export const getReport          = id     => client.get(`/evaluate/${id}`)
export const listReports        = ()     => client.get('/evaluate/')

// Export
export const downloadReportJson = id => client.get(`/report/${id}/json`, { responseType: 'blob' })
export const downloadReportCsv  = id => client.get(`/report/${id}/csv`,  { responseType: 'blob' })

export default client
