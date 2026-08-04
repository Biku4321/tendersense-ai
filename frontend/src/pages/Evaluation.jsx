import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { runEvaluation } from '../api/client'
import useTenderStore from '../store/useTenderStore'
import { downloadReportJson, downloadReportCsv } from '../api/client'
import { Download, FileText, CheckCircle, XCircle, AlertTriangle, ChevronDown, ChevronUp, BarChart3, Filter } from 'lucide-react'

const STATUS_CFG = {
  eligible:      { label:'Eligible',      color:'#10b981', bg:'rgba(16,185,129,0.1)',  border:'rgba(16,185,129,0.25)', icon:CheckCircle  },
  not_eligible:  { label:'Not Eligible',  color:'#ef4444', bg:'rgba(239,68,68,0.1)',   border:'rgba(239,68,68,0.25)',  icon:XCircle      },
  manual_review: { label:'Review',        color:'#f59e0b', bg:'rgba(245,158,11,0.1)',  border:'rgba(245,158,11,0.25)', icon:AlertTriangle },
  pass:          { label:'Pass',          color:'#10b981', bg:'rgba(16,185,129,0.08)', border:'rgba(16,185,129,0.2)',  icon:CheckCircle  },
  fail:          { label:'Fail',          color:'#ef4444', bg:'rgba(239,68,68,0.08)',  border:'rgba(239,68,68,0.2)',   icon:XCircle      },
  review:        { label:'Review',        color:'#f59e0b', bg:'rgba(245,158,11,0.08)', border:'rgba(245,158,11,0.2)',  icon:AlertTriangle },
}

function Badge({ status }) {
  const k = (status||'').toLowerCase()
  const c = STATUS_CFG[k] || { label:status, color:'#94a3b8', bg:'rgba(255,255,255,0.05)', border:'rgba(255,255,255,0.1)' }
  const Icon = c.icon
  return (
    <span style={{ display:'inline-flex', alignItems:'center', gap:5, padding:'3px 10px', borderRadius:999, fontSize:11, fontWeight:700, background:c.bg, color:c.color, border:`1px solid ${c.border}`, whiteSpace:'nowrap', letterSpacing:'0.03em' }}>
      {Icon && <Icon size={11} />}{c.label}
    </span>
  )
}

function download(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a'); a.href=url; a.download=name; a.click()
  URL.revokeObjectURL(url)
}

export default function Evaluation() {
  const navigate = useNavigate()
  const { tender, bidders, report, setReport } = useTenderStore()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [expandedId, setExpandedId] = useState(null)
  const [filterStatus, setFilterStatus] = useState('all')
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    if (!report && tender && bidders.length) runEval()
  }, [])

  // Animate progress while loading
  useEffect(() => {
    if (!loading) { setProgress(0); return }
    setProgress(10)
    const intervals = [
      setTimeout(() => setProgress(30), 800),
      setTimeout(() => setProgress(55), 2000),
      setTimeout(() => setProgress(75), 4000),
      setTimeout(() => setProgress(88), 7000),
    ]
    return () => intervals.forEach(clearTimeout)
  }, [loading])

  const runEval = async () => {
    setLoading(true); setError('')
    try {
      const { data } = await runEvaluation(tender.id, bidders.map(b => b.id))
      setReport(data); setProgress(100)
    } catch (err) {
      setError(err.response?.data?.detail || 'Evaluation failed. Please retry.')
    } finally { setTimeout(() => setLoading(false), 400) }
  }

  if (!tender) return (
    <div style={{ textAlign:'center', padding:'60px 24px' }}>
      <BarChart3 size={40} color="var(--text-muted)" style={{ margin:'0 auto 16px' }} />
      <div style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:8 }}>Nothing to evaluate</div>
      <div style={{ fontSize:13, color:'var(--text-muted)', marginBottom:20 }}>Upload a tender and add bidders first.</div>
      <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">Start over</button>
    </div>
  )

  if (loading) return (
    <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:360, gap:24 }}>
      <div style={{ width:80, height:80, borderRadius:'50%', background:'rgba(59,130,246,0.08)', border:'1px solid rgba(59,130,246,0.2)', display:'flex', alignItems:'center', justifyContent:'center' }}>
        <span className="spin" style={{ fontSize:32, color:'#3b82f6' }}>⟳</span>
      </div>
      <div style={{ textAlign:'center' }}>
        <div style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:8 }}>Evaluating bidders…</div>
        <div style={{ fontSize:13, color:'var(--text-muted)', marginBottom:20 }}>AI is extracting values and matching criteria</div>
        <div style={{ width:280, margin:'0 auto' }}>
          <div className="progress-track">
            <div className="progress-fill" style={{ width:`${progress}%`, transition:'width 0.6s ease' }} />
          </div>
          <div style={{ fontSize:11, color:'var(--text-muted)', marginTop:8 }}>{progress}% complete</div>
        </div>
      </div>
    </div>
  )

  if (error) return (
    <div style={{ maxWidth:540 }}>
      <div style={{ padding:'16px 20px', borderRadius:10, background:'rgba(239,68,68,0.07)', border:'1px solid rgba(239,68,68,0.2)', color:'#f87171', fontSize:14, marginBottom:16, lineHeight:1.5 }}>
        ⚠ {error}
      </div>
      <button onClick={runEval} className="btn btn-ghost" style={{ gap:8 }}>↺ Retry Evaluation</button>
    </div>
  )

  if (!report) return null

  const evals = report.bidder_evaluations || []
  const criteria = evals[0]?.criteria_verdicts?.map(v => v.criterion_label) || []

  const filtered = filterStatus === 'all' ? evals : evals.filter(e => e.overall_status === filterStatus)

  const handleDownload = async (type) => {
    try {
      const fn = type === 'json' ? downloadReportJson : downloadReportCsv
      const { data } = await fn(report.id)
      download(data, `tendersense_${type}_${report.id.slice(0,8)}.${type}`)
    } catch {}
  }

  return (
    <div className="fade-up">
      {/* Header */}
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:24, gap:16, flexWrap:'wrap' }}>
        <div>
          <h1 style={H1}>Evaluation Results</h1>
          <p style={{ fontSize:13, color:'var(--text-muted)' }}>
            {tender.title || tender.filename} · {report.total_bidders} bidders · {tender.criteria?.length} criteria
          </p>
        </div>
        <div style={{ display:'flex', gap:8 }}>
          <button onClick={() => handleDownload('csv')} className="btn btn-ghost btn-sm" style={{ gap:7 }}>
            <Download size={13} /> CSV
          </button>
          <button onClick={() => handleDownload('json')} className="btn btn-ghost btn-sm" style={{ gap:7 }}>
            <Download size={13} /> JSON
          </button>
          <button onClick={() => navigate('/app/audit')} className="btn btn-ghost btn-sm" style={{ gap:7 }}>
            <FileText size={13} /> Audit Trail
          </button>
        </div>
      </div>

      {/* Summary cards */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:24 }} className="stagger">
        {[
          { label:'Total',        value:report.total_bidders,        color:'var(--text-primary)', suffix:' bidders' },
          { label:'Eligible',     value:report.eligible_count,        color:'#10b981' },
          { label:'Not Eligible', value:report.not_eligible_count,    color:'#ef4444' },
          { label:'Needs Review', value:report.manual_review_count,   color:'#f59e0b' },
        ].map(s => (
          <div key={s.label} className="glass" style={{ padding:'16px 20px' }}>
            <div style={{ fontSize:10, color:'var(--text-muted)', letterSpacing:'0.08em', textTransform:'uppercase', marginBottom:8 }}>{s.label}</div>
            <div style={{ fontFamily:'Syne, sans-serif', fontSize:34, fontWeight:800, color:s.color, letterSpacing:'-0.04em', lineHeight:1 }}>
              {s.value}<span style={{ fontSize:14, fontWeight:400, color:'var(--text-muted)' }}>{s.suffix||''}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Filter bar */}
      <div style={{ display:'flex', gap:8, marginBottom:16, alignItems:'center' }}>
        <Filter size={14} color="var(--text-muted)" />
        {[
          { k:'all',           label:`All (${evals.length})` },
          { k:'eligible',      label:`Eligible (${report.eligible_count})` },
          { k:'not_eligible',  label:`Not Eligible (${report.not_eligible_count})` },
          { k:'manual_review', label:`Review (${report.manual_review_count})` },
        ].map(({ k, label }) => (
          <button key={k} onClick={() => setFilterStatus(k)}
            className={`btn btn-sm ${filterStatus===k?'btn-primary':'btn-ghost'}`}
            style={{ fontSize:12 }}>
            {label}
          </button>
        ))}
      </div>

      {/* Results table */}
      <div className="glass" style={{ overflow:'hidden', marginBottom:14 }}>
        {/* Table header */}
        <div style={{ display:'grid', gridTemplateColumns:`220px repeat(${Math.min(criteria.length,5)},1fr) 120px`, padding:'10px 18px', borderBottom:'1px solid var(--border-faint)', background:'rgba(255,255,255,0.015)' }}>
          {['Bidder',...criteria.slice(0,5),'Verdict'].map((h,i) => (
            <div key={i} style={{ fontSize:10, color:'var(--text-muted)', fontWeight:700, letterSpacing:'0.07em', textTransform:'uppercase' }}>{h}</div>
          ))}
        </div>

        {/* Rows */}
        {filtered.map(ev => (
          <BidderRow key={ev.bidder_id} ev={ev} criteria={criteria} expanded={expandedId===ev.bidder_id} onToggle={() => setExpandedId(p => p===ev.bidder_id ? null : ev.bidder_id)} />
        ))}
      </div>

      <p style={{ fontSize:12, color:'var(--text-muted)', textAlign:'right' }}>
        Click any row to expand per-criterion explainability ·{' '}
        <button onClick={() => navigate('/app/audit')} style={{ background:'none', border:'none', color:'#60a5fa', cursor:'pointer', fontSize:12, fontWeight:500 }}>
          View audit trail →
        </button>
      </p>
    </div>
  )
}

function BidderRow({ ev, criteria, expanded, onToggle }) {
  const cfg = STATUS_CFG[ev.overall_status] || {}
  return (
    <>
      <div onClick={onToggle} style={{ display:'grid', gridTemplateColumns:`220px repeat(${Math.min(criteria.length,5)},1fr) 120px`, padding:'13px 18px', cursor:'pointer', borderBottom:'1px solid var(--border-faint)', transition:'background 0.15s', background:expanded?'rgba(255,255,255,0.025)':'transparent' }}
        onMouseEnter={e => { if (!expanded) e.currentTarget.style.background='rgba(255,255,255,0.02)' }}
        onMouseLeave={e => { if (!expanded) e.currentTarget.style.background='transparent' }}>
        <div style={{ display:'flex', alignItems:'center', gap:8, fontSize:13, color:'var(--text-secondary)', fontWeight:500 }}>
          <span style={{ color:expanded?'#60a5fa':'var(--text-muted)', fontSize:10 }}>{expanded?'▼':'▶'}</span>
          <span style={{ overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{ev.bidder_name}</span>
        </div>
        {ev.criteria_verdicts.slice(0,5).map(v => (
          <div key={v.criterion_id} style={{ display:'flex', alignItems:'center' }}>
            <Badge status={v.status} />
          </div>
        ))}
        <div style={{ display:'flex', alignItems:'center' }}>
          <Badge status={ev.overall_status} />
        </div>
      </div>

      {expanded && (
        <div style={{ padding:'16px 20px 20px', borderBottom:'1px solid var(--border-faint)', background:'rgba(0,0,0,0.25)' }}>
          {/* Overall reason */}
          <div style={{ marginBottom:14, padding:'10px 14px', borderRadius:8, background:`${cfg.color}0a`, border:`1px solid ${cfg.color}22` }}>
            <span style={{ fontSize:11, fontWeight:700, color:cfg.color, letterSpacing:'0.05em', textTransform:'uppercase' }}>Overall · </span>
            <span style={{ fontSize:13, color:'var(--text-secondary)' }}>{ev.overall_reason}</span>
          </div>
          {/* Per-criterion cards */}
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(300px,1fr))', gap:10 }}>
            {ev.criteria_verdicts.map(v => {
              const vc = STATUS_CFG[(v.status||'').toLowerCase()] || {}
              return (
                <div key={v.criterion_id} style={{ padding:'12px 14px', borderRadius:10, border:`1px solid ${vc.color}22`, background:`${vc.color}06` }}>
                  <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:10 }}>
                    <span style={{ fontSize:12, fontWeight:700, color:'var(--text-primary)' }}>{v.criterion_label}</span>
                    <Badge status={v.status} />
                  </div>
                  <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:8, marginBottom:8 }}>
                    <div>
                      <div style={{ fontSize:9, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:3 }}>Extracted</div>
                      <div style={{ fontSize:12, fontWeight:600, color:'var(--text-primary)', fontFamily:'JetBrains Mono, monospace' }}>{v.extracted_value || '—'}</div>
                    </div>
                    <div>
                      <div style={{ fontSize:9, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:3 }}>Required</div>
                      <div style={{ fontSize:12, fontWeight:600, color:'var(--text-primary)', fontFamily:'JetBrains Mono, monospace' }}>{v.expected_value || '—'}</div>
                    </div>
                  </div>
                  <div style={{ fontSize:11.5, color:'var(--text-muted)', lineHeight:1.55 }}>{v.reason}</div>
                  {v.source_document && (
                    <div style={{ fontSize:10, color:'var(--text-dim)', marginTop:6 }}>Source: {v.source_document}</div>
                  )}
                  {v.review_reason && (
                    <div style={{ marginTop:6, fontSize:10.5, color:'#fbbf24', lineHeight:1.5 }}>⚠ {v.review_reason}</div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}
    </>
  )
}

const H1 = { fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', marginBottom:6, color:'var(--text-primary)' }
