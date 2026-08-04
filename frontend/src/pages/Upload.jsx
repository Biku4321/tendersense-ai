import { useState, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, X, CheckCircle, Plus, Trash2, ChevronRight } from 'lucide-react'
import { uploadTender, uploadBidder } from '../api/client'
import useTenderStore from '../store/useTenderStore'

const ACCEPT = '.pdf,.docx,.doc,.jpg,.jpeg,.png,.tiff,.webp'

export default function UploadPage() {
  const navigate = useNavigate()
  const { setTender, addBidder, bidders } = useTenderStore()
  const [tender, setLocalTender] = useState(null)
  const [tenderFile, setTenderFile] = useState(null)
  const [tenderLoading, setTenderLoading] = useState(false)
  const [tenderError, setTenderError] = useState('')
  const [dragOver, setDragOver] = useState(false)

  const [bidderName, setBidderName] = useState('')
  const [bidderFiles, setBidderFiles] = useState([])
  const [bidderLoading, setBidderLoading] = useState(false)
  const [bidderError, setBidderError] = useState('')
  const bidderRef = useRef()

  const [localBidders, setLocalBidders] = useState([])

  const handleDrop = useCallback((e) => {
    e.preventDefault(); setDragOver(false)
    const f = e.dataTransfer.files[0]
    if (f) setTenderFile(f)
  }, [])

  const handleTenderUpload = async () => {
    if (!tenderFile) return
    setTenderLoading(true); setTenderError('')
    try {
      const { data } = await uploadTender(tenderFile)
      setLocalTender(data); setTender(data)
    } catch (err) {
      setTenderError(err.response?.data?.detail || 'Upload failed. Check file format.')
    } finally { setTenderLoading(false) }
  }

  const handleAddBidder = async () => {
    if (!bidderName.trim() || !bidderFiles.length || !tender) return
    setBidderLoading(true); setBidderError('')
    try {
      const { data } = await uploadBidder(bidderName.trim(), tender.id, bidderFiles)
      const b = { ...data, localName: bidderName.trim() }
      setLocalBidders(p => [...p, b])
      addBidder(b)
      setBidderName(''); setBidderFiles([])
      if (bidderRef.current) bidderRef.current.value = ''
    } catch (err) {
      setBidderError(err.response?.data?.detail || 'Bidder upload failed.')
    } finally { setBidderLoading(false) }
  }

  const removeBidder = (id) => {
    setLocalBidders(p => p.filter(b => b.id !== id))
  }

  return (
    <div className="fade-up" style={{ maxWidth:700 }}>
      <div style={{ marginBottom:28 }}>
        <h1 style={H1}>Upload Documents</h1>
        <p style={SUB}>Upload the tender document and all bidder submissions. Supports PDF, DOCX, scanned images, and photographs — OCR included.</p>
      </div>

      {/* ── Tender section ── */}
      <SectionCard title="1. Tender Document" done={!!tender}>
        {tender ? (
          <div style={{ display:'flex', alignItems:'center', gap:14, padding:'16px 20px', borderRadius:10, background:'rgba(16,185,129,0.05)', border:'1px solid rgba(16,185,129,0.2)' }}>
            <div style={{ width:40, height:40, borderRadius:10, background:'rgba(16,185,129,0.12)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
              <CheckCircle size={20} color="#10b981" />
            </div>
            <div style={{ flex:1 }}>
              <div style={{ fontSize:14, fontWeight:600, color:'var(--text-primary)', marginBottom:3 }}>{tender.filename}</div>
              <div style={{ fontSize:12, color:'var(--text-muted)' }}>
                {tender.criteria?.length || 0} criteria extracted ·{' '}
                Confidence: <span style={{ color:'#10b981', fontWeight:600 }}>{((tender.extraction_confidence||0)*100).toFixed(0)}%</span>
              </div>
            </div>
            <div style={{ display:'flex', gap:6, flexWrap:'wrap' }}>
              {tender.criteria?.slice(0,3).map(c => (
                <span key={c.id} className="badge badge-blue" style={{ fontSize:10 }}>{c.type}</span>
              ))}
              {(tender.criteria?.length||0) > 3 && <span className="badge badge-gray" style={{ fontSize:10 }}>+{tender.criteria.length-3}</span>}
            </div>
          </div>
        ) : (
          <>
            <div
              className={`drop-zone ${dragOver ? 'drag-over' : ''} ${tenderFile ? 'done' : ''}`}
              onDragOver={e => { e.preventDefault(); setDragOver(true) }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              onClick={() => !tenderFile && document.getElementById('tender-input').click()}
              style={{ cursor: tenderFile ? 'default' : 'pointer' }}>
              <input id="tender-input" type="file" accept={ACCEPT} style={{ display:'none' }} onChange={e => setTenderFile(e.target.files[0])} />
              {tenderFile ? (
                <div>
                  <FileText size={32} color="#3b82f6" style={{ margin:'0 auto 12px' }} />
                  <div style={{ fontSize:14, fontWeight:600, color:'var(--text-primary)', marginBottom:4 }}>{tenderFile.name}</div>
                  <div style={{ fontSize:12, color:'var(--text-muted)' }}>{(tenderFile.size/1024/1024).toFixed(2)} MB</div>
                </div>
              ) : (
                <div>
                  <Upload size={32} color="var(--text-muted)" style={{ margin:'0 auto 14px' }} />
                  <div style={{ fontSize:14, fontWeight:600, color:'var(--text-secondary)', marginBottom:6 }}>Drop tender document here</div>
                  <div style={{ fontSize:12, color:'var(--text-muted)' }}>or click to browse · PDF, DOCX, JPG, PNG</div>
                </div>
              )}
            </div>
            {tenderError && <ErrorMsg msg={tenderError} />}
            <button onClick={handleTenderUpload} disabled={!tenderFile || tenderLoading} className="btn btn-primary" style={{ width:'100%', padding:'12px' }}>
              {tenderLoading ? <><span className="spin">⟳</span> Extracting criteria…</> : 'Upload & Extract Criteria'}
            </button>
          </>
        )}
      </SectionCard>

      {/* ── Bidders section ── */}
      {tender && (
        <SectionCard title="2. Add Bidder Submissions" done={localBidders.length > 0}>
          <div style={{ display:'grid', gap:10, marginBottom:14 }}>
            <div>
              <label style={LABEL}>Company / Bidder name</label>
              <input className="input" value={bidderName} onChange={e => setBidderName(e.target.value)}
                placeholder="e.g. M/s Apex Solutions Ltd"
                onKeyDown={e => e.key === 'Enter' && bidderFiles.length && handleAddBidder()} />
            </div>
            <div>
              <label style={LABEL}>Documents (multiple allowed)</label>
              <input ref={bidderRef} type="file" multiple accept={ACCEPT}
                onChange={e => setBidderFiles(Array.from(e.target.files))}
                style={{ display:'block', width:'100%', padding:'10px 14px', background:'var(--bg-raised)', border:'1px solid var(--border-default)', borderRadius:10, color:'var(--text-secondary)', fontSize:13, cursor:'pointer' }} />
              {bidderFiles.length > 0 && (
                <div style={{ marginTop:8, display:'flex', gap:6, flexWrap:'wrap' }}>
                  {bidderFiles.map((f,i) => (
                    <span key={i} className="badge badge-blue" style={{ fontSize:11 }}>
                      <FileText size={10} /> {f.name}
                    </span>
                  ))}
                </div>
              )}
            </div>
            {bidderError && <ErrorMsg msg={bidderError} />}
            <button onClick={handleAddBidder} disabled={!bidderName.trim() || !bidderFiles.length || bidderLoading} className="btn btn-ghost" style={{ gap:8 }}>
              {bidderLoading ? <><span className="spin">⟳</span> Uploading…</> : <><Plus size={15} /> Add Bidder</>}
            </button>
          </div>

          {/* Bidder list */}
          {localBidders.length > 0 && (
            <div style={{ display:'flex', flexDirection:'column', gap:8 }}>
              <div style={{ fontSize:11, fontWeight:700, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:4 }}>
                {localBidders.length} bidder{localBidders.length !== 1 ? 's' : ''} added
              </div>
              {localBidders.map((b, i) => (
                <div key={b.id} style={{ display:'flex', alignItems:'center', gap:12, padding:'11px 16px', borderRadius:10, background:'var(--bg-raised)', border:'1px solid var(--border-faint)' }}>
                  <div style={{ width:28, height:28, borderRadius:8, background:'rgba(59,130,246,0.1)', border:'1px solid rgba(59,130,246,0.2)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:12, fontWeight:700, color:'#60a5fa', flexShrink:0 }}>
                    {i+1}
                  </div>
                  <div style={{ flex:1 }}>
                    <div style={{ fontSize:13, fontWeight:600, color:'var(--text-primary)' }}>{b.name}</div>
                    <div style={{ fontSize:11, color:'var(--text-muted)', marginTop:2 }}>
                      {b.documents?.length || 0} document{b.documents?.length !== 1 ? 's' : ''} parsed
                    </div>
                  </div>
                  <span className="badge badge-green" style={{ fontSize:10 }}>Ready</span>
                  <button onClick={() => removeBidder(b.id)} className="btn btn-icon" style={{ background:'none', border:'none', color:'var(--text-muted)', cursor:'pointer' }}>
                    <Trash2 size={13} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      )}

      {/* ── Next button ── */}
      {tender && localBidders.length > 0 && (
        <div style={{ marginTop:8 }}>
          <button onClick={() => navigate('/app/criteria')} className="btn btn-primary" style={{ width:'100%', padding:'14px', fontSize:15, gap:10 }}>
            Review Extracted Criteria
            <ChevronRight size={18} />
          </button>
          <p style={{ textAlign:'center', fontSize:12, color:'var(--text-muted)', marginTop:10 }}>
            {tender.criteria?.length || 0} criteria · {localBidders.length} bidders ready for evaluation
          </p>
        </div>
      )}
    </div>
  )
}

function SectionCard({ title, done, children }) {
  return (
    <div className="glass" style={{ padding:24, marginBottom:16 }}>
      <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:20 }}>
        <div style={{ width:22, height:22, borderRadius:'50%', background: done ? '#10b981' : 'var(--bg-overlay)', border: done ? 'none' : '1px solid var(--border-default)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
          {done ? <CheckCircle size={14} color="white" /> : <div style={{ width:6, height:6, borderRadius:'50%', background:'var(--text-muted)' }} />}
        </div>
        <h2 style={{ fontFamily:'Syne, sans-serif', fontSize:16, fontWeight:700, color:'var(--text-primary)', letterSpacing:'-0.02em' }}>{title}</h2>
      </div>
      {children}
    </div>
  )
}

function ErrorMsg({ msg }) {
  return (
    <div style={{ padding:'10px 14px', borderRadius:8, background:'rgba(239,68,68,0.07)', border:'1px solid rgba(239,68,68,0.2)', color:'#f87171', fontSize:13 }}>
      {msg}
    </div>
  )
}

const H1   = { fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', marginBottom:8, color:'var(--text-primary)' }
const SUB  = { color:'var(--text-muted)', fontSize:13.5, lineHeight:1.65 }
const LABEL = { display:'block', fontSize:11.5, fontWeight:600, color:'var(--text-secondary)', marginBottom:7, letterSpacing:'0.01em' }
