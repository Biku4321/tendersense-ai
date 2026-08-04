import { useNavigate } from 'react-router-dom'
import { Shield, Download, Clock, User, Cpu, RefreshCw, CheckCircle, Copy } from 'lucide-react'
import { useState } from 'react'
import useTenderStore from '../store/useTenderStore'
import { downloadReportJson, downloadReportCsv } from '../api/client'

function download(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a'); a.href=url; a.download=name; a.click()
  URL.revokeObjectURL(url)
}

const ACTOR_CFG = {
  ai:     { label:'AI',     color:'#60a5fa', bg:'rgba(59,130,246,0.1)',  border:'rgba(59,130,246,0.22)' },
  system: { label:'System', color:'#94a3b8', bg:'rgba(255,255,255,0.05)', border:'rgba(255,255,255,0.1)' },
}

export default function Report() {
  const navigate = useNavigate()
  const { report, tender } = useTenderStore()
  const [copied, setCopied] = useState(false)
  const [search, setSearch] = useState('')

  if (!report) return (
    <div style={{ textAlign:'center', padding:'60px 24px' }}>
      <Shield size={40} color="var(--text-muted)" style={{ margin:'0 auto 16px' }} />
      <div style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:8 }}>No audit trail yet</div>
      <div style={{ fontSize:13, color:'var(--text-muted)', marginBottom:20 }}>Complete an evaluation to generate a signed audit trail.</div>
      <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">Start evaluation</button>
    </div>
  )

  const entries = report.audit_log || []
  const lastEntry = entries[entries.length - 1]
  const hash = lastEntry?.details?.audit_hash || ''

  const filtered = search
    ? entries.filter(e => e.action?.toLowerCase().includes(search.toLowerCase()) || e.actor?.toLowerCase().includes(search.toLowerCase()))
    : entries

  const copyHash = () => {
    navigator.clipboard.writeText(hash).then(() => { setCopied(true); setTimeout(() => setCopied(false), 2000) })
  }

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
          <h1 style={H1}>Audit Trail</h1>
          <p style={{ fontSize:13, color:'var(--text-muted)' }}>
            {tender?.title || tender?.filename} · {entries.length} entries · SHA-256 signed
          </p>
        </div>
        <div style={{ display:'flex', gap:8 }}>
          <button onClick={() => handleDownload('csv')} className="btn btn-ghost btn-sm" style={{ gap:7 }}>
            <Download size={13} /> CSV
          </button>
          <button onClick={() => handleDownload('json')} className="btn btn-ghost btn-sm" style={{ gap:7 }}>
            <Download size={13} /> JSON
          </button>
        </div>
      </div>

      {/* Hash card */}
      {hash && (
        <div className="glass" style={{ padding:'18px 22px', marginBottom:20, display:'flex', alignItems:'center', gap:16, flexWrap:'wrap' }}>
          <div style={{ width:36, height:36, borderRadius:10, background:'rgba(16,185,129,0.1)', border:'1px solid rgba(16,185,129,0.22)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
            <Shield size={18} color="#10b981" />
          </div>
          <div style={{ flex:1, minWidth:200 }}>
            <div style={{ fontSize:11, fontWeight:700, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:4 }}>Report Integrity Hash</div>
            <div style={{ fontFamily:'JetBrains Mono, monospace', fontSize:12, color:'var(--text-secondary)', wordBreak:'break-all' }}>{hash}</div>
          </div>
          <div style={{ display:'flex', gap:8, flexShrink:0 }}>
            <button onClick={copyHash} className="btn btn-ghost btn-sm" style={{ gap:6 }}>
              {copied ? <><CheckCircle size={12} color="#10b981" /> Copied!</> : <><Copy size={12} /> Copy hash</>}
            </button>
          </div>
        </div>
      )}

      {/* Stats row */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:12, marginBottom:20 }}>
        {[
          { icon:Shield, label:'Total entries',  value:entries.length,                   color:'#3b82f6' },
          { icon:Cpu,    label:'AI decisions',   value:entries.filter(e=>e.actor==='ai').length,   color:'#8b5cf6' },
          { icon:User,   label:'System actions', value:entries.filter(e=>e.actor!=='ai').length,   color:'#06b6d4' },
        ].map(s => (
          <div key={s.label} className="glass" style={{ padding:'16px 20px', display:'flex', alignItems:'center', gap:14 }}>
            <div style={{ width:36, height:36, borderRadius:9, background:`${s.color}12`, border:`1px solid ${s.color}22`, display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
              <s.icon size={16} color={s.color} />
            </div>
            <div>
              <div style={{ fontFamily:'Syne, sans-serif', fontSize:26, fontWeight:800, color:'var(--text-primary)', letterSpacing:'-0.04em' }}>{s.value}</div>
              <div style={{ fontSize:11, color:'var(--text-muted)' }}>{s.label}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Search */}
      <div style={{ marginBottom:16 }}>
        <input className="input" placeholder="Search log entries…" value={search} onChange={e => setSearch(e.target.value)} style={{ fontSize:13 }} />
      </div>

      {/* Log entries */}
      <div className="glass" style={{ overflow:'hidden', marginBottom:14 }}>
        <div style={{ display:'grid', gridTemplateColumns:'160px 80px 1fr', padding:'10px 18px', borderBottom:'1px solid var(--border-faint)', background:'rgba(255,255,255,0.015)' }}>
          {['Timestamp','Actor','Action'].map(h => (
            <div key={h} style={{ fontSize:10, fontWeight:700, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase' }}>{h}</div>
          ))}
        </div>
        {filtered.map((entry, i) => {
          const isAI = entry.actor === 'ai'
          const ac = ACTOR_CFG[entry.actor] || ACTOR_CFG.system
          const isLast = entry.action?.includes('Overall')
          return (
            <div key={i} style={{ display:'grid', gridTemplateColumns:'160px 80px 1fr', alignItems:'flex-start', padding:'11px 18px', borderBottom:i<filtered.length-1?'1px solid var(--border-faint)':'none', background:i%2===0?'rgba(255,255,255,0.008)':'transparent', transition:'background 0.1s' }}
              onMouseEnter={e => e.currentTarget.style.background='rgba(255,255,255,0.025)'}
              onMouseLeave={e => e.currentTarget.style.background=i%2===0?'rgba(255,255,255,0.008)':'transparent'}>
              <span style={{ fontSize:11, color:'var(--text-muted)', fontFamily:'JetBrains Mono, monospace', paddingTop:1 }}>
                {new Date(entry.timestamp).toLocaleTimeString('en-IN', { hour:'2-digit', minute:'2-digit', second:'2-digit' })}
              </span>
              <span style={{ display:'inline-flex', alignItems:'center', height:'fit-content', padding:'2px 8px', borderRadius:4, fontSize:9.5, fontWeight:700, letterSpacing:'0.06em', background:ac.bg, color:ac.color, border:`1px solid ${ac.border}` }}>
                {ac.label}
              </span>
              <span style={{ fontSize:12.5, color:isLast?'var(--text-primary)':'var(--text-secondary)', lineHeight:1.5, fontWeight:isLast?600:400 }}>
                {entry.action}
              </span>
            </div>
          )
        })}
      </div>

      <div style={{ fontSize:12, color:'var(--text-muted)', lineHeight:1.6, padding:'14px 16px', borderRadius:8, background:'rgba(255,255,255,0.02)', border:'1px solid var(--border-faint)' }}>
        <strong style={{ color:'var(--text-secondary)' }}>Tamper-proof guarantee:</strong> This log is append-only and SHA-256 signed. Any modification to evaluation data will produce a different hash. Suitable for government procurement audit and RTI compliance.
      </div>
    </div>
  )
}

const H1 = { fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', marginBottom:6, color:'var(--text-primary)' }
