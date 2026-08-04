import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronRight, Filter, Search, AlertCircle, CheckCircle } from 'lucide-react'
import useTenderStore from '../store/useTenderStore'

const TYPE_META = {
  financial:    { color:'#3b82f6', label:'Financial' },
  technical:    { color:'#f472b6', label:'Technical' },
  experience:   { color:'#a78bfa', label:'Experience' },
  compliance:   { color:'#10b981', label:'Compliance' },
  certification:{ color:'#fb923c', label:'Certification' },
  other:        { color:'#94a3b8', label:'Other' },
}

export default function Criteria() {
  const navigate = useNavigate()
  const { tender, bidders } = useTenderStore()
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')

  if (!tender) return (
    <div style={{ textAlign:'center', padding:'60px 24px' }}>
      <AlertCircle size={40} color="var(--text-muted)" style={{ margin:'0 auto 16px' }} />
      <div style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:8 }}>No tender loaded</div>
      <div style={{ fontSize:13, color:'var(--text-muted)', marginBottom:20 }}>Upload a tender document first to see extracted criteria.</div>
      <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">Go to Upload</button>
    </div>
  )

  const criteria = tender.criteria || []
  const filtered = criteria.filter(c => {
    const matchFilter = filter === 'all' || (filter === 'mandatory' ? c.mandatory : !c.mandatory) || filter === c.type
    const matchSearch = !search || c.label.toLowerCase().includes(search.toLowerCase()) || c.raw_text?.toLowerCase().includes(search.toLowerCase())
    return matchFilter && matchSearch
  })

  const types = [...new Set(criteria.map(c => c.type))]
  const mandatoryCount = criteria.filter(c => c.mandatory).length

  return (
    <div className="fade-up" style={{ maxWidth:860 }}>
      <div style={{ marginBottom:24 }}>
        <h1 style={H1}>Extracted Criteria</h1>
        <div style={{ display:'flex', alignItems:'center', gap:16, flexWrap:'wrap' }}>
          <p style={{ fontSize:13.5, color:'var(--text-muted)' }}>
            From <span style={{ color:'var(--text-secondary)', fontWeight:500 }}>{tender.filename}</span>
          </p>
          <div style={{ display:'flex', gap:8 }}>
            <span className="badge badge-green">
              <CheckCircle size={10} /> {criteria.length} criteria
            </span>
            <span className="badge badge-red">{mandatoryCount} mandatory</span>
            <span className="badge badge-blue">{((tender.extraction_confidence||0)*100).toFixed(0)}% confidence</span>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div style={{ display:'flex', gap:10, marginBottom:20, flexWrap:'wrap', alignItems:'center' }}>
        <div style={{ position:'relative', flex:1, minWidth:200 }}>
          <Search size={14} color="var(--text-muted)" style={{ position:'absolute', left:12, top:'50%', transform:'translateY(-50%)', pointerEvents:'none' }} />
          <input className="input" placeholder="Search criteria…" value={search} onChange={e => setSearch(e.target.value)} style={{ paddingLeft:36, fontSize:13 }} />
        </div>
        <div style={{ display:'flex', gap:6, flexWrap:'wrap' }}>
          {[{ k:'all', label:'All' }, { k:'mandatory', label:'Mandatory' }, { k:'optional', label:'Optional' }, ...types.map(t => ({ k:t, label:TYPE_META[t]?.label || t }))].map(({ k, label }) => (
            <button key={k} onClick={() => setFilter(k)}
              className={`btn btn-sm ${filter===k ? 'btn-primary' : 'btn-ghost'}`}
              style={{ fontSize:12 }}>
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Criteria list */}
      {filtered.length === 0 ? (
        <div style={{ textAlign:'center', padding:'40px', color:'var(--text-muted)', fontSize:13 }}>No criteria match your filters.</div>
      ) : (
        <div style={{ display:'flex', flexDirection:'column', gap:8, marginBottom:24 }} className="stagger">
          {filtered.map((c, i) => <CriterionRow key={c.id} criterion={c} index={i} />)}
        </div>
      )}

      {/* Footer bar */}
      <div className="glass" style={{ padding:'16px 20px', display:'flex', alignItems:'center', gap:16, flexWrap:'wrap' }}>
        <div style={{ display:'flex', gap:16, fontSize:13, color:'var(--text-muted)', flex:1, flexWrap:'wrap' }}>
          <span><span style={{ color:'var(--text-primary)', fontWeight:600 }}>{mandatoryCount}</span> mandatory</span>
          <span><span style={{ color:'var(--text-primary)', fontWeight:600 }}>{criteria.length - mandatoryCount}</span> optional</span>
          <span><span style={{ color:'var(--text-primary)', fontWeight:600 }}>{bidders.length}</span> bidders ready</span>
        </div>
        <button onClick={() => navigate('/app/evaluation')} className="btn btn-primary" style={{ gap:8 }}>
          Run Evaluation <ChevronRight size={15} />
        </button>
      </div>
    </div>
  )
}

function CriterionRow({ criterion: c, index }) {
  const [open, setOpen] = useState(false)
  const meta = TYPE_META[c.type] || TYPE_META.other
  return (
    <div className="glass glass-hover" style={{ overflow:'hidden', cursor:'pointer' }} onClick={() => setOpen(p => !p)}>
      <div style={{ display:'flex', alignItems:'center', gap:14, padding:'14px 18px' }}>
        <span style={{ fontSize:11, color:'var(--text-muted)', minWidth:24, fontFamily:'JetBrains Mono, monospace' }}>C{String(index+1).padStart(2,'0')}</span>
        <span style={{ fontSize:10, padding:'3px 9px', borderRadius:999, background:`${meta.color}14`, color:meta.color, border:`1px solid ${meta.color}22`, fontWeight:700, letterSpacing:'0.05em', flexShrink:0 }}>
          {meta.label.toUpperCase()}
        </span>
        <div style={{ flex:1, minWidth:0 }}>
          <div style={{ fontSize:13.5, fontWeight:600, color:'var(--text-primary)', marginBottom:3 }}>{c.label}</div>
          <div style={{ fontSize:11.5, color:'var(--text-muted)' }}>
            Required: <span style={{ color:'var(--text-secondary)' }}>{c.threshold || '—'}</span>
            {c.unit ? ` (${c.unit})` : ''} ·{' '}
            Comparison: <span style={{ color:'var(--text-secondary)', fontFamily:'JetBrains Mono, monospace', fontSize:10 }}>{c.comparison || '—'}</span>
          </div>
        </div>
        <span style={{ fontSize:10, padding:'3px 9px', borderRadius:999, fontWeight:700, flexShrink:0,
          ...(c.mandatory
            ? { background:'rgba(239,68,68,0.08)', color:'#f87171', border:'1px solid rgba(239,68,68,0.2)' }
            : { background:'rgba(255,255,255,0.04)', color:'var(--text-muted)', border:'1px solid var(--border-faint)' })
        }}>
          {c.mandatory ? 'MANDATORY' : 'OPTIONAL'}
        </span>
        <span style={{ color:'var(--text-muted)', fontSize:11, flexShrink:0 }}>{open ? '▲' : '▼'}</span>
      </div>
      {open && (
        <div style={{ padding:'12px 18px 16px', borderTop:'1px solid var(--border-faint)', background:'rgba(0,0,0,0.2)' }}>
          <div style={{ fontSize:11.5, color:'var(--text-secondary)', lineHeight:1.65, fontStyle:'italic' }}>"{c.raw_text}"</div>
        </div>
      )}
    </div>
  )
}

const H1  = { fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', marginBottom:10, color:'var(--text-primary)' }
