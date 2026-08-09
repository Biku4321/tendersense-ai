import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { listTemplates, createTemplate, deleteTemplate } from '../api/client'
import useTenderStore from '../store/useTenderStore'
import { Layers, Plus, Trash2, CheckCircle, Clock } from 'lucide-react'

export default function Templates() {
  const navigate = useNavigate()
  const { tender } = useTenderStore()
  const [templates, setTemplates] = useState([])
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState({ name:'', description:'', category:'general' })
  const [showForm, setShowForm] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const load = async () => {
    try {
      const { data } = await listTemplates()
      setTemplates(data)
    } catch {} finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!tender) { setError('Upload a tender first to save its criteria as a template.'); return }
    if (!form.name.trim()) { setError('Template name is required.'); return }
    setCreating(true); setError('')
    try {
      await createTemplate({ ...form, tender_id: tender.id })
      setSuccess(`Template "${form.name}" saved successfully!`)
      setForm({ name:'', description:'', category:'general' })
      setShowForm(false)
      await load()
      setTimeout(() => setSuccess(''), 3000)
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to create template.')
    } finally { setCreating(false) }
  }

  const handleDelete = async (id, name) => {
    if (!confirm(`Delete template "${name}"?`)) return
    try {
      await deleteTemplate(id)
      setTemplates(p => p.filter(t => t.id !== id))
    } catch (e) {
      setError(e.response?.data?.detail || 'Delete failed.')
    }
  }

  const CATEGORIES = ['general','it_hardware','security_services','construction','medical_supplies','consulting','other']

  return (
    <div className="fade-in" style={{ maxWidth:800 }}>
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:28, gap:16 }}>
        <div>
          <h1 style={H1}>Criteria Templates</h1>
          <p style={{ fontSize:13, color:'var(--text-muted)' }}>
            Save frequently used criteria sets. Apply to future tenders instantly.
          </p>
        </div>
        <button onClick={() => setShowForm(p => !p)} className="btn btn-primary btn-sm" style={{ gap:6 }}>
          <Plus size={14} /> Save Current Tender
        </button>
      </div>

      {success && (
        <div style={{ display:'flex', alignItems:'center', gap:10, padding:'12px 16px', borderRadius:10, background:'rgba(16,185,129,0.07)', border:'1px solid rgba(16,185,129,0.2)', color:'#34d399', fontSize:13, marginBottom:16 }}>
          <CheckCircle size={15} /> {success}
        </div>
      )}

      {error && (
        <div style={{ padding:'12px 16px', borderRadius:10, background:'rgba(239,68,68,0.07)', border:'1px solid rgba(239,68,68,0.2)', color:'#f87171', fontSize:13, marginBottom:16 }}>
          {error}
        </div>
      )}

      {showForm && (
        <div className="glass" style={{ padding:24, marginBottom:20 }}>
          <h3 style={{ fontFamily:'Syne, sans-serif', fontSize:16, fontWeight:700, marginBottom:16 }}>
            Save as Template
            {tender && <span style={{ fontSize:12, color:'var(--text-muted)', fontFamily:'Inter, sans-serif', fontWeight:400, marginLeft:10 }}>from: {tender.filename} · {tender.criteria?.length} criteria</span>}
          </h3>
          {!tender && (
            <div style={{ padding:'10px 14px', borderRadius:8, background:'rgba(245,158,11,0.07)', border:'1px solid rgba(245,158,11,0.2)', color:'#fbbf24', fontSize:13, marginBottom:16 }}>
              ⚠ No tender loaded. Upload a tender first, then save its criteria here.
            </div>
          )}
          <form onSubmit={handleCreate} style={{ display:'flex', flexDirection:'column', gap:14 }}>
            <div>
              <label style={LABEL}>Template Name</label>
              <input className="input" placeholder="e.g. CRPF Security Equipment Standard" value={form.name} onChange={e => setForm(p => ({...p, name:e.target.value}))} required />
            </div>
            <div>
              <label style={LABEL}>Description (optional)</label>
              <input className="input" placeholder="Brief description of when to use this template" value={form.description} onChange={e => setForm(p => ({...p, description:e.target.value}))} />
            </div>
            <div>
              <label style={LABEL}>Category</label>
              <select className="input" value={form.category} onChange={e => setForm(p => ({...p, category:e.target.value}))} style={{ cursor:'pointer' }}>
                {CATEGORIES.map(c => <option key={c} value={c}>{c.replace(/_/g,' ').replace(/\b\w/g,l=>l.toUpperCase())}</option>)}
              </select>
            </div>
            <div style={{ display:'flex', gap:10 }}>
              <button type="submit" disabled={creating || !tender} className="btn btn-primary btn-sm">
                {creating ? <span className="spin">⟳</span> : 'Save Template'}
              </button>
              <button type="button" onClick={() => setShowForm(false)} className="btn btn-ghost btn-sm">Cancel</button>
            </div>
          </form>
        </div>
      )}

      {loading ? (
        <div style={{ display:'flex', justifyContent:'center', padding:'40px' }}>
          <span className="spin" style={{ fontSize:24, color:'#3b82f6' }}>⟳</span>
        </div>
      ) : templates.length === 0 ? (
        <div style={{ textAlign:'center', padding:'60px 24px' }}>
          <div style={{ width:52, height:52, borderRadius:14, background:'var(--bg-raised)', border:'1px solid var(--border-subtle)', display:'flex', alignItems:'center', justifyContent:'center', margin:'0 auto 18px' }}>
            <Layers size={22} color="var(--text-muted)" />
          </div>
          <div style={{ fontFamily:'Syne, sans-serif', fontSize:17, fontWeight:700, color:'var(--text-primary)', marginBottom:8 }}>No templates yet</div>
          <div style={{ fontSize:13, color:'var(--text-muted)', lineHeight:1.6, maxWidth:320, margin:'0 auto 20px' }}>
            Upload a tender, then save its extracted criteria as a reusable template.
          </div>
          <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">Upload Tender →</button>
        </div>
      ) : (
        <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
          {templates.map(t => (
            <div key={t.id} className="glass glass-hover" style={{ padding:'18px 22px', display:'flex', alignItems:'center', gap:16 }}>
              <div style={{ width:44, height:44, borderRadius:11, background:'rgba(59,130,246,0.1)', border:'1px solid rgba(59,130,246,0.2)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
                <Layers size={20} color="#60a5fa" />
              </div>
              <div style={{ flex:1, minWidth:0 }}>
                <div style={{ fontSize:14, fontWeight:600, color:'var(--text-primary)', marginBottom:4 }}>{t.name}</div>
                <div style={{ display:'flex', gap:12, flexWrap:'wrap', fontSize:12, color:'var(--text-muted)' }}>
                  <span>{t.criteria_count} criteria</span>
                  <span>·</span>
                  <span>{t.category.replace(/_/g,' ')}</span>
                  {t.description && <><span>·</span><span style={{ fontStyle:'italic' }}>{t.description}</span></>}
                </div>
              </div>
              <div style={{ display:'flex', alignItems:'center', gap:10, flexShrink:0 }}>
                <div style={{ textAlign:'right', marginRight:4 }}>
                  <div style={{ fontSize:10, color:'var(--text-muted)', letterSpacing:'0.06em', textTransform:'uppercase' }}>Used</div>
                  <div style={{ fontFamily:'Syne, sans-serif', fontSize:20, fontWeight:800, color:'var(--text-primary)' }}>{t.usage_count}×</div>
                </div>
                <button onClick={() => handleDelete(t.id, t.name)} className="btn btn-icon btn-danger" title="Delete template">
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

const H1   = { fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', marginBottom:8, color:'var(--text-primary)' }
const LABEL = { display:'block', fontSize:12, fontWeight:600, color:'var(--text-secondary)', marginBottom:7 }
