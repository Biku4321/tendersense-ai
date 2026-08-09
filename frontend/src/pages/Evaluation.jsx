import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { runEvaluation, downloadReportCsv, downloadReportJson, downloadReportExcel, getReportFraud, compareBidders } from '../api/client'
import useTenderStore from '../store/useTenderStore'
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, Tooltip } from 'recharts'
import { Download, AlertTriangle, Shield, BarChart3, ChevronDown, ChevronUp, Filter } from 'lucide-react'

const STATUS_COLOR = { eligible:'#10b981', not_eligible:'#ef4444', manual_review:'#f59e0b' }
const VERDICT_COLOR = { pass:'#10b981', fail:'#ef4444', manual_review:'#f59e0b' }
const RISK_COLOR = { low:'#10b981', medium:'#f59e0b', high:'#ef4444' }

function dl(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a'); a.href = url; a.download = name; a.click()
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
  const [activeTab, setActiveTab] = useState('results')
  const [fraudData, setFraudData] = useState(null)
  const [compareData, setCompareData] = useState(null)
  const [selectedBidders, setSelectedBidders] = useState([])
  const [comparing, setComparing] = useState(false)

  useEffect(() => { if (!report && tender && bidders.length) runEval() }, [])

  useEffect(() => {
    if (!loading) { setProgress(0); return }
    setProgress(10)
    const t = [
      setTimeout(() => setProgress(30), 800),
      setTimeout(() => setProgress(60), 2500),
      setTimeout(() => setProgress(82), 5000),
      setTimeout(() => setProgress(92), 8000),
    ]
    return () => t.forEach(clearTimeout)
  }, [loading])

  const runEval = async () => {
    setLoading(true); setError('')
    try {
      const { data } = await runEvaluation(tender.id, bidders.map(b => b.id), {
        run_fraud_detection: true,
        run_conflict_detection: true,
      })
      setReport(data); setProgress(100)
    } catch (e) {
      setError(e.response?.data?.detail || 'Evaluation failed. Please retry.')
    } finally { setTimeout(() => setLoading(false), 300) }
  }

  const handleDownload = async (type) => {
    try {
      const fns = { json: downloadReportJson, csv: downloadReportCsv, excel: downloadReportExcel }
      const { data } = await fns[type](report.id)
      dl(data, `tendersense_${type}_${report.id.slice(0,8)}.${type === 'excel' ? 'xlsx' : type}`)
    } catch {}
  }

  const handleCompare = async () => {
    if (selectedBidders.length < 2) return
    setComparing(true)
    try {
      const { data } = await compareBidders(report.id, selectedBidders)
      setCompareData(data); setActiveTab('compare')
    } catch (e) {
      setError('Compare failed: ' + (e.response?.data?.detail || e.message))
    } finally { setComparing(false) }
  }

  if (!tender) return (
    <div style={{ textAlign:'center', padding:'60px 0' }}>
      <BarChart3 size={40} color="var(--text-muted)" style={{ margin:'0 auto 16px' }} />
      <p style={{ color:'var(--text-muted)', fontSize:14, marginBottom:16 }}>No tender loaded.</p>
      <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">Go to Upload</button>
    </div>
  )

  if (loading) return (
    <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:360, gap:24 }}>
      <div style={{ width:72, height:72, borderRadius:'50%', background:'rgba(59,130,246,0.08)', border:'1px solid rgba(59,130,246,0.2)', display:'flex', alignItems:'center', justifyContent:'center' }}>
        <span className="spin" style={{ fontSize:28, color:'#3b82f6' }}>⟳</span>
      </div>
      <div style={{ textAlign:'center' }}>
        <div style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:8 }}>Evaluating…</div>
        <div style={{ fontSize:13, color:'var(--text-muted)', marginBottom:20 }}>AI extracting values · scoring criteria · detecting fraud</div>
        <div style={{ width:260, margin:'0 auto' }}>
          <div className="progress-track"><div className="progress-fill" style={{ width:`${progress}%` }} /></div>
          <div style={{ fontSize:11, color:'var(--text-muted)', marginTop:6 }}>{progress}%</div>
        </div>
      </div>
    </div>
  )

  if (error) return (
    <div style={{ maxWidth:500 }}>
      <div style={{ padding:'14px 18px', borderRadius:10, background:'rgba(239,68,68,0.07)', border:'1px solid rgba(239,68,68,0.2)', color:'#f87171', fontSize:13, marginBottom:14 }}>⚠ {error}</div>
      <button onClick={runEval} className="btn btn-ghost">↺ Retry</button>
    </div>
  )

  if (!report) return null

  const evals = report.bidder_evaluations || []
  const filtered = filterStatus === 'all' ? evals : evals.filter(e => e.overall_status === filterStatus)
  const criteria = evals[0]?.criteria_verdicts?.map(v => v.criterion_label) || []
  const conflicts = report.conflicts || []
  const fraudFlags = report.fraud_flags || []

  return (
    <div className="fade-in">
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:24, gap:16, flexWrap:'wrap' }}>
        <div>
          <h1 style={H1}>Evaluation Results</h1>
          <p style={{ fontSize:13, color:'var(--text-muted)' }}>
            {tender.title || tender.filename} · {report.total_bidders} bidders
            {report.top_bidder_score > 0 && (
              <span> · <span style={{ color:'#10b981', fontWeight:600 }}>Top score: {report.top_bidder_score.toFixed(1)}/100</span></span>
            )}
          </p>
        </div>
        <div style={{ display:'flex', gap:8, flexWrap:'wrap' }}>
          <button onClick={() => handleDownload('csv')} className="btn btn-ghost btn-sm"><Download size={13} /> CSV</button>
          <button onClick={() => handleDownload('json')} className="btn btn-ghost btn-sm"><Download size={13} /> JSON</button>
          <button onClick={() => handleDownload('excel')} className="btn btn-ghost btn-sm"><Download size={13} /> Excel</button>
        </div>
      </div>

      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:20 }}>
        {[
          { label:'Total', value:report.total_bidders, color:'var(--text-primary)' },
          { label:'Eligible', value:report.eligible_count, color:'#10b981' },
          { label:'Not Eligible', value:report.not_eligible_count, color:'#ef4444' },
          { label:'Review', value:report.manual_review_count, color:'#f59e0b' },
        ].map(s => (
          <div key={s.label} className="glass" style={{ padding:'16px 20px' }}>
            <div style={{ fontSize:10, color:'var(--text-muted)', letterSpacing:'0.08em', textTransform:'uppercase', marginBottom:8 }}>{s.label}</div>
            <div style={{ fontFamily:'Syne, sans-serif', fontSize:34, fontWeight:800, color:s.color, letterSpacing:'-0.04em' }}>{s.value}</div>
          </div>
        ))}
      </div>

      {(conflicts.length > 0 || fraudFlags.length > 0) && (
        <div style={{ display:'flex', gap:10, marginBottom:16, flexWrap:'wrap' }}>
          {conflicts.length > 0 && (
            <div style={{ flex:1, minWidth:240, padding:'12px 16px', borderRadius:10, background:'rgba(139,92,246,0.07)', border:'1px solid rgba(139,92,246,0.2)', display:'flex', alignItems:'center', gap:10 }}>
              <AlertTriangle size={16} color="#a78bfa" />
              <span style={{ fontSize:13, color:'#a78bfa', fontWeight:600 }}>{conflicts.length} criteria conflict{conflicts.length>1?'s':''} detected</span>
              <button onClick={() => setActiveTab('conflicts')} style={{ marginLeft:'auto', fontSize:11, color:'#a78bfa', background:'none', border:'none', cursor:'pointer', textDecoration:'underline' }}>View</button>
            </div>
          )}
          {fraudFlags.length > 0 && (
            <div style={{ flex:1, minWidth:240, padding:'12px 16px', borderRadius:10, background:'rgba(239,68,68,0.07)', border:'1px solid rgba(239,68,68,0.2)', display:'flex', alignItems:'center', gap:10 }}>
              <Shield size={16} color="#f87171" />
              <span style={{ fontSize:13, color:'#f87171', fontWeight:600 }}>{fraudFlags.length} fraud flag{fraudFlags.length>1?'s':''} detected</span>
              <button onClick={() => setActiveTab('fraud')} style={{ marginLeft:'auto', fontSize:11, color:'#f87171', background:'none', border:'none', cursor:'pointer', textDecoration:'underline' }}>View</button>
            </div>
          )}
        </div>
      )}

      <div style={{ display:'flex', gap:4, marginBottom:16, borderBottom:'1px solid var(--border-faint)', paddingBottom:0 }}>
        {[
          { k:'results', label:'Results' },
          { k:'conflicts', label:`Conflicts (${conflicts.length})` },
          { k:'fraud', label:`Fraud (${fraudFlags.length})` },
          { k:'compare', label:'Compare' },
        ].map(t => (
          <button key={t.k} onClick={() => setActiveTab(t.k)}
            style={{ padding:'9px 16px', border:'none', background:'none', cursor:'pointer', fontFamily:'Inter, sans-serif', fontSize:13, fontWeight:activeTab===t.k?700:400, color:activeTab===t.k?'var(--text-primary)':'var(--text-muted)', borderBottom:activeTab===t.k?'2px solid #3b82f6':'2px solid transparent', marginBottom:-1, transition:'all 0.15s' }}>
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'results' && (
        <>
          <div style={{ display:'flex', gap:8, marginBottom:14, alignItems:'center', flexWrap:'wrap' }}>
            <Filter size={14} color="var(--text-muted)" />
            {[
              { k:'all', label:`All (${evals.length})` },
              { k:'eligible', label:`Eligible (${report.eligible_count})` },
              { k:'not_eligible', label:`Not Eligible (${report.not_eligible_count})` },
              { k:'manual_review', label:`Review (${report.manual_review_count})` },
            ].map(f => (
              <button key={f.k} onClick={() => setFilterStatus(f.k)}
                className={`btn btn-sm ${filterStatus===f.k?'btn-primary':'btn-ghost'}`}
                style={{ fontSize:12 }}>{f.label}</button>
            ))}
            {selectedBidders.length >= 2 && (
              <button onClick={handleCompare} disabled={comparing} className="btn btn-ghost btn-sm" style={{ marginLeft:'auto', color:'#60a5fa' }}>
                {comparing ? <span className="spin">⟳</span> : `Compare ${selectedBidders.length} bidders →`}
              </button>
            )}
          </div>
          <div className="glass" style={{ overflow:'hidden', marginBottom:12 }}>
            <div style={{ display:'grid', gridTemplateColumns:`32px 220px repeat(${Math.min(criteria.length,5)},1fr) 90px 90px 120px`, padding:'10px 18px', borderBottom:'1px solid var(--border-faint)', background:'rgba(255,255,255,0.015)' }}>
              {['', 'Bidder', ...criteria.slice(0,5), 'Score', 'Risk', 'Verdict'].map((h,i) => (
                <div key={i} style={{ fontSize:10, color:'var(--text-muted)', fontWeight:700, letterSpacing:'0.07em', textTransform:'uppercase' }}>{h}</div>
              ))}
            </div>
            {filtered.map(ev => (
              <BidderRow key={ev.bidder_id} ev={ev} criteria={criteria}
                expanded={expandedId===ev.bidder_id}
                onToggle={() => setExpandedId(p => p===ev.bidder_id?null:ev.bidder_id)}
                selected={selectedBidders.includes(ev.bidder_id)}
                onSelect={() => setSelectedBidders(p => p.includes(ev.bidder_id) ? p.filter(x=>x!==ev.bidder_id) : [...p, ev.bidder_id])} />
            ))}
          </div>
          <p style={{ fontSize:12, color:'var(--text-muted)' }}>
            Click row to expand criterion detail · Checkbox to select for compare ·{' '}
            <span style={{ color:'#60a5fa', cursor:'pointer' }} onClick={() => navigate('/app/audit')}>Audit Trail →</span>
          </p>
        </>
      )}

      {activeTab === 'conflicts' && (
        <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
          {conflicts.length === 0
            ? <div style={{ textAlign:'center', padding:'40px', color:'var(--text-muted)', fontSize:14 }}>✅ No conflicts detected in tender criteria.</div>
            : conflicts.map((c, i) => (
              <div key={i} style={{ padding:'16px 20px', borderRadius:10, border:`1px solid ${c.severity==='critical'?'rgba(239,68,68,0.3)':c.severity==='warning'?'rgba(245,158,11,0.3)':'rgba(59,130,246,0.3)'}`, background:c.severity==='critical'?'rgba(239,68,68,0.05)':c.severity==='warning'?'rgba(245,158,11,0.05)':'rgba(59,130,246,0.05)' }}>
                <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:10 }}>
                  <span style={{ fontSize:10, padding:'3px 9px', borderRadius:999, fontWeight:700, letterSpacing:'0.05em', background:c.severity==='critical'?'rgba(239,68,68,0.15)':'rgba(245,158,11,0.15)', color:c.severity==='critical'?'#f87171':'#fbbf24' }}>{c.severity.toUpperCase()}</span>
                  <span style={{ fontSize:13, color:'var(--text-secondary)', fontWeight:600 }}>{c.criteria_labels.join(' + ')}</span>
                </div>
                <p style={{ fontSize:13, color:'var(--text-secondary)', marginBottom:8, lineHeight:1.6 }}>{c.description}</p>
                <p style={{ fontSize:12, color:'var(--text-muted)', fontStyle:'italic' }}>💡 {c.suggestion}</p>
              </div>
            ))
          }
        </div>
      )}

      {activeTab === 'fraud' && (
        <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
          {fraudFlags.length === 0
            ? <div style={{ textAlign:'center', padding:'40px', color:'var(--text-muted)', fontSize:14 }}>✅ No fraud indicators detected.</div>
            : fraudFlags.map((f, i) => (
              <div key={i} style={{ padding:'16px 20px', borderRadius:10, border:'1px solid rgba(239,68,68,0.3)', background:'rgba(239,68,68,0.05)' }}>
                <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:10 }}>
                  <Shield size={14} color="#f87171" />
                  <span style={{ fontSize:12, padding:'3px 9px', borderRadius:999, background:'rgba(239,68,68,0.15)', color:'#f87171', fontWeight:700 }}>{f.flag_type.replace(/_/g,' ').toUpperCase()}</span>
                  <span style={{ fontSize:13, color:'var(--text-secondary)', fontWeight:600 }}>{f.bidder_names.join(' & ')}</span>
                  <span style={{ marginLeft:'auto', fontSize:12, color:'#f87171', fontWeight:700 }}>Similarity: {(f.similarity_score*100).toFixed(0)}%</span>
                </div>
                <p style={{ fontSize:13, color:'var(--text-secondary)', lineHeight:1.6 }}>{f.description}</p>
              </div>
            ))
          }
        </div>
      )}

      {activeTab === 'compare' && (
        <div>
          {!compareData
            ? (
              <div style={{ textAlign:'center', padding:'40px' }}>
                <p style={{ fontSize:14, color:'var(--text-muted)', marginBottom:16 }}>Select 2+ bidders using checkboxes in Results tab, then click Compare.</p>
                <button onClick={() => setActiveTab('results')} className="btn btn-ghost btn-sm">← Back to Results</button>
              </div>
            )
            : (
              <>
                <h3 style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:20 }}>
                  Comparing {compareData.bidders_compared} Bidders
                </h3>
                <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:20 }}>
                  <div className="glass" style={{ padding:24 }}>
                    <h4 style={{ fontSize:14, fontWeight:600, marginBottom:16, color:'var(--text-secondary)' }}>Radar Chart</h4>
                    <ResponsiveContainer width="100%" height={280}>
                      <RadarChart data={compareData.criteria_labels.map((label, i) => ({
                        label: label.length > 12 ? label.slice(0,12)+'…' : label,
                        ...Object.fromEntries(compareData.radar_data.map(r => [r.bidder, r[label] || 0]))
                      }))}>
                        <PolarGrid stroke="rgba(255,255,255,0.08)" />
                        <PolarAngleAxis dataKey="label" tick={{ fill:'var(--text-muted)', fontSize:10 }} />
                        <Tooltip contentStyle={{ background:'var(--bg-overlay)', border:'1px solid var(--border-default)', borderRadius:8, fontSize:12 }} />
                        {compareData.radar_data.map((r, i) => (
                          <Radar key={r.bidder} name={r.bidder} dataKey={r.bidder}
                            stroke={['#3b82f6','#10b981','#f59e0b','#8b5cf6','#ef4444'][i % 5]}
                            fill={['#3b82f6','#10b981','#f59e0b','#8b5cf6','#ef4444'][i % 5]}
                            fillOpacity={0.15} strokeWidth={2} />
                        ))}
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="glass" style={{ padding:24 }}>
                    <h4 style={{ fontSize:14, fontWeight:600, marginBottom:16, color:'var(--text-secondary)' }}>Rankings</h4>
                    {compareData.rankings.map((r, i) => (
                      <div key={r.bidder_id} style={{ display:'flex', alignItems:'center', gap:12, padding:'10px 0', borderBottom:i<compareData.rankings.length-1?'1px solid var(--border-faint)':'none' }}>
                        <div style={{ width:28, height:28, borderRadius:'50%', background:i===0?'rgba(245,158,11,0.15)':'var(--bg-raised)', border:i===0?'1px solid rgba(245,158,11,0.3)':'1px solid var(--border-faint)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:12, fontWeight:700, color:i===0?'#fbbf24':'var(--text-muted)', flexShrink:0 }}>#{i+1}</div>
                        <div style={{ flex:1 }}>
                          <div style={{ fontSize:13, fontWeight:600, color:'var(--text-primary)' }}>{r.name}</div>
                          <div style={{ fontSize:11, color:'var(--text-muted)' }}>{r.recommendation}</div>
                        </div>
                        <div style={{ textAlign:'right' }}>
                          <div style={{ fontFamily:'Syne, sans-serif', fontSize:20, fontWeight:800, color:STATUS_COLOR[r.status]||'var(--text-primary)' }}>{r.score.toFixed(0)}</div>
                          <div style={{ fontSize:10, color:'var(--text-muted)' }}>/100</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )
          }
        </div>
      )}
    </div>
  )
}

function BidderRow({ ev, criteria, expanded, onToggle, selected, onSelect }) {
  const oc = STATUS_COLOR[ev.overall_status] || '#94a3b8'
  const rc = RISK_COLOR[ev.risk_level] || '#94a3b8'
  return (
    <>
      <div style={{ display:'grid', gridTemplateColumns:`32px 220px repeat(${Math.min(criteria.length,5)},1fr) 90px 90px 120px`, padding:'12px 18px', borderBottom:'1px solid var(--border-faint)', cursor:'pointer', transition:'background 0.15s', alignItems:'center' }}
        onMouseEnter={e=>e.currentTarget.style.background='rgba(255,255,255,0.02)'}
        onMouseLeave={e=>e.currentTarget.style.background='transparent'}>
        <input type="checkbox" checked={selected} onChange={onSelect} onClick={e=>e.stopPropagation()}
          style={{ width:14, height:14, cursor:'pointer', accentColor:'#3b82f6' }} />
        <div onClick={onToggle} style={{ display:'flex', alignItems:'center', gap:8, fontSize:13, fontWeight:500, color:'var(--text-secondary)' }}>
          <span style={{ color:'var(--text-muted)', fontSize:10 }}>{expanded?'▼':'▶'}</span>
          <span style={{ overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{ev.bidder_name}</span>
        </div>
        {ev.criteria_verdicts.slice(0,5).map(v => (
          <div key={v.criterion_id} onClick={onToggle}>
            <span style={{ fontSize:10, padding:'3px 8px', borderRadius:999, fontWeight:700, background:`${VERDICT_COLOR[v.status]}14`, color:VERDICT_COLOR[v.status], border:`1px solid ${VERDICT_COLOR[v.status]}30` }}>
              {v.status==='pass'?'✓':v.status==='fail'?'✗':'⚠'}
            </span>
          </div>
        ))}
        <div onClick={onToggle} style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:800, color:oc }}>{ev.score?.toFixed(0) || '—'}</div>
        <div onClick={onToggle}>
          <span style={{ fontSize:10, padding:'3px 8px', borderRadius:999, fontWeight:700, background:`${rc}14`, color:rc, border:`1px solid ${rc}25` }}>
            {ev.risk_level?.toUpperCase() || '—'}
          </span>
        </div>
        <div onClick={onToggle}>
          <span style={{ fontSize:11, padding:'4px 10px', borderRadius:999, fontWeight:700, background:`${oc}12`, color:oc, border:`1px solid ${oc}28` }}>
            {ev.overall_status?.replace('_',' ')}
          </span>
        </div>
      </div>
      {expanded && (
        <div style={{ padding:'14px 20px 20px', borderBottom:'1px solid var(--border-faint)', background:'rgba(0,0,0,0.2)' }}>
          <div style={{ padding:'10px 14px', borderRadius:8, background:`${oc}08`, border:`1px solid ${oc}20`, marginBottom:14 }}>
            <span style={{ fontSize:11, fontWeight:700, color:oc }}>Overall: </span>
            <span style={{ fontSize:13, color:'var(--text-secondary)' }}>{ev.overall_reason}</span>
            {ev.recommendation && <span style={{ fontSize:12, color:'var(--text-muted)', display:'block', marginTop:4 }}>💡 {ev.recommendation}</span>}
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(290px,1fr))', gap:10 }}>
            {ev.criteria_verdicts.map(v => {
              const vc = VERDICT_COLOR[v.status] || '#94a3b8'
              return (
                <div key={v.criterion_id} style={{ padding:'12px 14px', borderRadius:10, border:`1px solid ${vc}22`, background:`${vc}06` }}>
                  <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:8 }}>
                    <span style={{ fontSize:12, fontWeight:700, color:'var(--text-primary)' }}>{v.criterion_label}</span>
                    <span style={{ fontSize:10, padding:'3px 8px', borderRadius:999, fontWeight:700, background:`${vc}15`, color:vc }}>{v.status}</span>
                  </div>
                  <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:8, marginBottom:8 }}>
                    <div>
                      <div style={{ fontSize:9, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:3 }}>Extracted</div>
                      <div style={{ fontSize:12, fontWeight:600, color:'var(--text-primary)', fontFamily:'JetBrains Mono, monospace' }}>{v.extracted_value||'—'}</div>
                    </div>
                    <div>
                      <div style={{ fontSize:9, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:3 }}>Required</div>
                      <div style={{ fontSize:12, fontWeight:600, color:'var(--text-primary)', fontFamily:'JetBrains Mono, monospace' }}>{v.expected_value||'—'}</div>
                    </div>
                  </div>
                  <div style={{ fontSize:11.5, color:'var(--text-muted)', lineHeight:1.55 }}>{v.reason}</div>
                  {v.score_contribution > 0 && <div style={{ fontSize:10, color:'#60a5fa', marginTop:5 }}>Score contribution: +{v.score_contribution.toFixed(1)} pts</div>}
                  {v.review_reason && <div style={{ fontSize:10.5, color:'#fbbf24', marginTop:4 }}>⚠ {v.review_reason}</div>}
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
