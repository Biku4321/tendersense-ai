import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { runEvaluation } from '../api/client'
import useTenderStore from '../store/useTenderStore'
import BidderRow from '../components/BidderRow'
import VerdictBadge from '../components/VerdictBadge'
import ExportButton from '../components/ExportButton'

export default function Evaluation() {
  const navigate = useNavigate()
  const { tender, bidders, report, setReport, setStep } = useTenderStore()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!report && tender && bidders.length) runEval()
  }, [])

  const runEval = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await runEvaluation(tender.id, bidders.map((b) => b.id))
      setReport(res.data)
      setStep('report')
    } catch (e) {
      setError(e.response?.data?.detail || 'Evaluation failed')
    } finally {
      setLoading(false)
    }
  }

  if (!tender) return <div style={{ color: '#64748b', fontSize: 13 }}>No tender loaded. <span style={{ color: '#60a5fa', cursor: 'pointer' }} onClick={() => navigate('/')}>Start over →</span></div>

  if (loading) return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: 320, gap: 16 }}>
      <div className="spin" style={{ fontSize: 28, color: '#60a5fa' }}>⟳</div>
      <div style={{ color: '#64748b', fontSize: 13 }}>Running evaluation — extracting values and matching criteria…</div>
    </div>
  )

  if (error) return (
    <div style={{ maxWidth: 600 }}>
      <div style={errBox}>{error}</div>
      <button onClick={runEval} style={retryBtn}>Retry Evaluation</button>
    </div>
  )

  if (!report) return null

  const evals = report.bidder_evaluations || []
  const criteriaLabels = evals[0]?.criteria_verdicts?.map(v => v.criterion_label) || []

  return (
    <div className="fade-in">
      <div style={{ marginBottom: 24, display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 style={h1}>Evaluation Results</h1>
          <p style={sub}>{tender.title || tender.filename} · {report.total_bidders} bidders · {tender.criteria?.length} criteria</p>
        </div>
        <ExportButton reportId={report.id} />
      </div>

      {/* Stats */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12, marginBottom: 24 }}>
        {[
          { label: 'Total', value: report.total_bidders, color: '#e2e8f0' },
          { label: 'Eligible', value: report.eligible_count, color: '#34d399' },
          { label: 'Not Eligible', value: report.not_eligible_count, color: '#f87171' },
          { label: 'Manual Review', value: report.manual_review_count, color: '#fbbf24' },
        ].map(s => (
          <div key={s.label} style={statCard}>
            <div style={{ fontSize: 10, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: 6 }}>{s.label}</div>
            <div style={{ fontSize: 32, fontFamily: 'Syne, sans-serif', fontWeight: 700, color: s.color }}>{s.value}</div>
          </div>
        ))}
      </div>

      {/* Table */}
      <div style={{ border: '1px solid rgba(255,255,255,0.07)', borderRadius: 10, overflow: 'hidden' }}>
        {/* Header */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: `2fr repeat(${criteriaLabels.length}, 1fr) 110px`,
          padding: '10px 18px', borderBottom: '1px solid rgba(255,255,255,0.07)',
          background: 'rgba(255,255,255,0.02)',
        }}>
          {['Bidder', ...criteriaLabels, 'Overall'].map((h, i) => (
            <div key={i} style={{ fontSize: 10, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.07em' }}>{h}</div>
          ))}
        </div>
        {evals.map((ev) => (
          <BidderRow key={ev.bidder_id} evaluation={ev} criteriaLabels={criteriaLabels} />
        ))}
      </div>

      <div style={{ marginTop: 14, fontSize: 12, color: '#475569', textAlign: 'right' }}>
        Click any row to expand criterion-level explainability ·{' '}
        <span style={{ color: '#60a5fa', cursor: 'pointer' }} onClick={() => navigate('/audit')}>View Audit Trail →</span>
      </div>
    </div>
  )
}

const h1 = { fontFamily: 'Syne, sans-serif', fontSize: 28, fontWeight: 800, letterSpacing: '-0.03em', marginBottom: 6, color: '#f1f5f9' }
const sub = { color: '#64748b', fontSize: 13 }
const statCard = { borderRadius: 10, border: '1px solid rgba(255,255,255,0.07)', background: 'rgba(255,255,255,0.02)', padding: '16px 18px' }
const errBox = { marginBottom: 14, padding: '10px 14px', borderRadius: 8, border: '1px solid rgba(239,68,68,0.3)', background: 'rgba(239,68,68,0.08)', color: '#f87171', fontSize: 13 }
const retryBtn = { padding: '9px 18px', borderRadius: 7, border: '1px solid rgba(59,130,246,0.3)', background: 'rgba(59,130,246,0.08)', color: '#60a5fa', fontSize: 13, cursor: 'pointer', fontFamily: 'inherit' }
