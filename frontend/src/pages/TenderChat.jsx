import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { askTender, getTenderConflicts, indexTenderRag } from '../api/client'
import useTenderStore from '../store/useTenderStore'
import { Send, Bot, User, Zap, AlertTriangle, RefreshCw } from 'lucide-react'

export default function TenderChat() {
  const navigate = useNavigate()
  const { tender } = useTenderStore()
  const [messages, setMessages] = useState([
    { role:'assistant', text:'Hello! I can answer any question about this tender document. Ask me about eligibility criteria, deadlines, requirements, or anything else.' }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [indexing, setIndexing] = useState(false)
  const [indexed, setIndexed] = useState(false)
  const [conflicts, setConflicts] = useState(null)
  const [conflictsLoading, setConflictsLoading] = useState(false)
  const bottomRef = useRef()

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior:'smooth' }) }, [messages])

  if (!tender) return (
    <div style={{ textAlign:'center', padding:'60px 0' }}>
      <Bot size={40} color="var(--text-muted)" style={{ margin:'0 auto 16px' }} />
      <p style={{ color:'var(--text-muted)', fontSize:14, marginBottom:16 }}>No tender loaded. Upload a tender first.</p>
      <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">Upload Tender</button>
    </div>
  )

  const handleIndex = async () => {
    setIndexing(true)
    try {
      await indexTenderRag(tender.id)
      setIndexed(true)
      setMessages(p => [...p, { role:'assistant', text:`✅ Tender indexed! I can now answer questions with precise source citations from "${tender.filename}".` }])
    } catch (e) {
      setMessages(p => [...p, { role:'assistant', text:`⚠ Indexing failed: ${e.response?.data?.detail || e.message}. You can still ask questions — I'll use the full document.` }])
    } finally { setIndexing(false) }
  }

  const handleSend = async () => {
    const q = input.trim()
    if (!q || loading) return
    setInput('')
    setMessages(p => [...p, { role:'user', text:q }])
    setLoading(true)
    try {
      const { data } = await askTender(tender.id, q)
      setMessages(p => [...p, {
        role:'assistant',
        text: data.answer,
        confidence: data.confidence,
        sources: data.sources,
        chunksUsed: data.chunks_used,
      }])
    } catch (e) {
      setMessages(p => [...p, { role:'assistant', text:`Error: ${e.response?.data?.detail || 'Could not get answer. Try indexing first.'}` }])
    } finally { setLoading(false) }
  }

  const handleConflicts = async () => {
    setConflictsLoading(true)
    try {
      const { data } = await getTenderConflicts(tender.id)
      setConflicts(data)
    } catch (e) {
      setConflicts({ conflict_count:0, conflicts:[] })
    } finally { setConflictsLoading(false) }
  }

  const SUGGESTED = [
    'What is the minimum annual turnover requirement?',
    'Which certifications are mandatory?',
    'What is the bid submission deadline?',
    'What experience is required?',
    'What is the EMD amount?',
  ]

  return (
    <div className="fade-in" style={{ maxWidth:800, display:'flex', flexDirection:'column', height:'calc(100vh - 120px)' }}>
      <div style={{ marginBottom:20 }}>
        <h1 style={H1}>Tender Q&A</h1>
        <p style={{ fontSize:13, color:'var(--text-muted)' }}>
          Ask anything about <strong style={{ color:'var(--text-secondary)' }}>{tender.title || tender.filename}</strong>
        </p>
      </div>

      <div style={{ display:'flex', gap:10, marginBottom:16, flexWrap:'wrap' }}>
        <button onClick={handleIndex} disabled={indexing || indexed} className="btn btn-ghost btn-sm" style={{ gap:6 }}>
          {indexing ? <span className="spin">⟳</span> : <Zap size={13} />}
          {indexed ? '✓ Indexed for RAG' : indexing ? 'Indexing…' : 'Enable Semantic Search'}
        </button>
        <button onClick={handleConflicts} disabled={conflictsLoading} className="btn btn-ghost btn-sm" style={{ gap:6 }}>
          {conflictsLoading ? <span className="spin">⟳</span> : <AlertTriangle size={13} />}
          Check Conflicts
        </button>
      </div>

      {conflicts && (
        <div style={{ padding:'12px 16px', borderRadius:10, marginBottom:14, background:'rgba(139,92,246,0.06)', border:'1px solid rgba(139,92,246,0.2)' }}>
          <div style={{ fontSize:13, fontWeight:600, color:'#a78bfa', marginBottom:conflicts.conflict_count>0?10:0 }}>
            {conflicts.conflict_count === 0 ? '✅ No criteria conflicts detected.' : `⚠ ${conflicts.conflict_count} conflict(s) found:`}
          </div>
          {conflicts.conflicts?.map((c, i) => (
            <div key={i} style={{ fontSize:12, color:'var(--text-secondary)', marginBottom:6, paddingLeft:12, borderLeft:'2px solid rgba(139,92,246,0.3)' }}>
              <span style={{ fontWeight:600, color:c.severity==='critical'?'#f87171':'#fbbf24' }}>{c.severity.toUpperCase()}: </span>
              {c.description}
            </div>
          ))}
        </div>
      )}

      <div style={{ flex:1, overflowY:'auto', display:'flex', flexDirection:'column', gap:14, padding:'4px 0', marginBottom:16 }}>
        {messages.map((m, i) => (
          <div key={i} style={{ display:'flex', gap:10, alignItems:'flex-start', flexDirection:m.role==='user'?'row-reverse':'row' }}>
            <div style={{ width:32, height:32, borderRadius:'50%', flexShrink:0, display:'flex', alignItems:'center', justifyContent:'center', background:m.role==='user'?'linear-gradient(135deg,#3b82f6,#8b5cf6)':'var(--bg-raised)', border:'1px solid var(--border-faint)' }}>
              {m.role==='user' ? <User size={15} color="white" /> : <Bot size={15} color="#60a5fa" />}
            </div>
            <div style={{ maxWidth:'80%' }}>
              <div style={{ padding:'12px 16px', borderRadius:m.role==='user'?'12px 12px 4px 12px':'12px 12px 12px 4px', background:m.role==='user'?'rgba(59,130,246,0.12)':'var(--bg-raised)', border:'1px solid var(--border-faint)', fontSize:13.5, color:'var(--text-primary)', lineHeight:1.65 }}>
                {m.text}
              </div>
              {m.confidence !== undefined && (
                <div style={{ fontSize:10.5, color:'var(--text-muted)', marginTop:5, display:'flex', gap:12 }}>
                  <span>Confidence: {(m.confidence*100).toFixed(0)}%</span>
                  {m.chunksUsed && <span>Chunks used: {m.chunksUsed}</span>}
                </div>
              )}
              {m.sources?.length > 0 && (
                <div style={{ marginTop:8, display:'flex', flexDirection:'column', gap:4 }}>
                  {m.sources.slice(0,2).map((s, si) => (
                    <div key={si} style={{ fontSize:11, color:'var(--text-muted)', padding:'6px 10px', borderRadius:6, background:'rgba(255,255,255,0.03)', border:'1px solid var(--border-faint)' }}>
                      <span style={{ color:'#60a5fa', fontWeight:600 }}>Chunk {s.index+1}</span> · similarity {(s.similarity*100).toFixed(0)}% · "{s.text.slice(0,80)}…"
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div style={{ display:'flex', gap:10, alignItems:'center' }}>
            <div style={{ width:32, height:32, borderRadius:'50%', background:'var(--bg-raised)', border:'1px solid var(--border-faint)', display:'flex', alignItems:'center', justifyContent:'center' }}>
              <Bot size={15} color="#60a5fa" />
            </div>
            <div style={{ padding:'12px 16px', borderRadius:'12px 12px 12px 4px', background:'var(--bg-raised)', border:'1px solid var(--border-faint)' }}>
              <span className="spin" style={{ fontSize:14, color:'#60a5fa' }}>⟳</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {messages.length <= 2 && (
        <div style={{ display:'flex', gap:8, flexWrap:'wrap', marginBottom:12 }}>
          {SUGGESTED.map(q => (
            <button key={q} onClick={() => { setInput(q) }}
              style={{ fontSize:12, padding:'6px 12px', borderRadius:999, border:'1px solid var(--border-default)', background:'var(--bg-raised)', color:'var(--text-muted)', cursor:'pointer', fontFamily:'Inter, sans-serif', transition:'all 0.15s' }}
              onMouseEnter={e=>{e.target.style.borderColor='#3b82f6';e.target.style.color='#60a5fa'}}
              onMouseLeave={e=>{e.target.style.borderColor='var(--border-default)';e.target.style.color='var(--text-muted)'}}>
              {q}
            </button>
          ))}
        </div>
      )}

      <div style={{ display:'flex', gap:10 }}>
        <input className="input" value={input} onChange={e=>setInput(e.target.value)}
          onKeyDown={e=>e.key==='Enter'&&!e.shiftKey&&handleSend()}
          placeholder="Ask about criteria, deadlines, requirements…"
          style={{ flex:1, fontSize:14 }} disabled={loading} />
        <button onClick={handleSend} disabled={!input.trim()||loading} className="btn btn-primary" style={{ padding:'10px 18px' }}>
          <Send size={16} />
        </button>
      </div>
    </div>
  )
}

const H1 = { fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', marginBottom:6, color:'var(--text-primary)' }
