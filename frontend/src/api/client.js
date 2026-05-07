import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 120000, // 2 min — LLM calls can be slow
})

// ── Tender ────────────────────────────────────────────────────────────────────
export const uploadTender = (file) => {
  const form = new FormData()
  form.append('file', file)
  return client.post('/tender/upload', form)
}

export const getTender = (tenderId) => client.get(`/tender/${tenderId}`)

// ── Bidder ────────────────────────────────────────────────────────────────────
export const uploadBidder = (bidderName, tenderId, files) => {
  const form = new FormData()
  form.append('bidder_name', bidderName)
  form.append('tender_id', tenderId)
  files.forEach((f) => form.append('files', f))
  return client.post('/bidder/upload', form)
}

export const getBidder = (bidderId) => client.get(`/bidder/${bidderId}`)

// ── Evaluation ────────────────────────────────────────────────────────────────
export const runEvaluation = (tenderId, bidderIds) =>
  client.post('/evaluate/', { tender_id: tenderId, bidder_ids: bidderIds })

export const getReport = (reportId) => client.get(`/evaluate/${reportId}`)

// ── Export ────────────────────────────────────────────────────────────────────
export const downloadReportJson = (reportId) =>
  client.get(`/report/${reportId}/json`, { responseType: 'blob' })

export const downloadReportCsv = (reportId) =>
  client.get(`/report/${reportId}/csv`, { responseType: 'blob' })
