import axios from 'axios'
import { useAuthStore } from '../store/useTenderStore'

const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const client = axios.create({ baseURL: BASE, timeout: 120000 })

client.interceptors.request.use(cfg => {
  const token = useAuthStore.getState().accessToken
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

client.interceptors.response.use(r => r, err => {
  if (err.response?.status === 401) {
    useAuthStore.getState().logout()
    window.location.href = '/login'
  }
  return Promise.reject(err)
})

export const login                = (email, password) => client.post('/auth/login', { email, password })
export const register             = (data) => client.post('/auth/register', data)
export const getMe                = () => client.get('/auth/me')

export const getDashboardStats    = () => client.get('/dashboard/stats')

export const uploadTender         = (file) => { const f = new FormData(); f.append('file', file); return client.post('/tender/upload', f) }
export const listTenders          = () => client.get('/tender/')
export const getTender            = (id) => client.get(`/tender/${id}`)

export const uploadBidder         = (name, tenderId, files) => {
  const f = new FormData()
  f.append('bidder_name', name); f.append('tender_id', tenderId)
  files.forEach(fi => f.append('files', fi))
  return client.post('/bidder/upload', f)
}

export const runEvaluation        = (tenderId, bidderIds, opts = {}) =>
  client.post('/evaluate/', { tender_id: tenderId, bidder_ids: bidderIds, ...opts })
export const getReport            = (id) => client.get(`/evaluate/${id}`)
export const listReports          = () => client.get('/evaluate/')

export const downloadReportJson   = (id) => client.get(`/report/${id}/json`, { responseType: 'blob' })
export const downloadReportCsv    = (id) => client.get(`/report/${id}/csv`, { responseType: 'blob' })
export const downloadReportExcel  = (id) => client.get(`/intelligence/report/${id}/excel`, { responseType: 'blob' })

export const askTender            = (id, question) => client.post(`/intelligence/tender/${id}/ask`, { question })
export const indexTenderRag       = (id) => client.post(`/intelligence/tender/${id}/index-rag`)
export const getTenderConflicts   = (id) => client.get(`/intelligence/tender/${id}/conflicts`)
export const getReportFraud       = (id) => client.get(`/intelligence/report/${id}/fraud`)
export const compareBidders       = (reportId, bidderIds) => client.post(`/intelligence/report/${reportId}/compare`, { report_id: reportId, bidder_ids: bidderIds })

export const listTemplates        = () => client.get('/templates/')
export const getTemplate          = (id) => client.get(`/templates/${id}`)
export const createTemplate       = (data) => client.post('/templates/', data)
export const deleteTemplate       = (id) => client.delete(`/templates/${id}`)

export default client
