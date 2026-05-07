import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadTender, uploadBidder } from '../api/client'
import useTenderStore from '../store/useTenderStore'

export default function Upload() {
  const navigate = useNavigate()
  const { setTender, addBidder, setStep } = useTenderStore()

  const [tenderFile, setTenderFile] = useState(null)
  const [tenderUploading, setTenderUploading] = useState(false)
  const [tender, setLocalTender] = useState(null)
  const [error, setError] = useState('')

  // Bidder form
  const [bidderName, setBidderName] = useState('')
  const [bidderFiles, setBidderFiles] = useState([])
  const [bidders, setBidders] = useState([])
  const [bidderUploading, setBidderUploading] = useState(false)
  const bidderFileRef = useRef()

  const handleTenderUpload = async () => {
    if (!tenderFile) return
    setTenderUploading(true)
    setError('')
    try {
      const res = await uploadTender(tenderFile)
      setLocalTender(res.data)
      setTender(res.data)
    } catch (e) {
      setError(e.response?.data?.detail || 'Tender upload failed')
    } finally {
      setTenderUploading(false)
    }
  }

  const handleAddBidder = async () => {
    if (!bidderName.trim() || !bidderFiles.length || !tender) return
    setBidderUploading(true)
    setError('')
    try {
      const res = await uploadBidder(bidderName, tender.id, bidderFiles)
      const b = { ...res.data, status: 'done' }
      setBidders((prev) => [...prev, b])
      addBidder(b)
      setBidderName('')
      setBidderFiles([])
      if (bidderFileRef.current) bidderFileRef.current.value = ''
    } catch (e) {
      setError(e.response?.data?.detail || 'Bidder upload failed')
    } finally {
      setBidderUploading(false)
    }
  }

  const handleNext = () => {
    setStep('criteria')
    navigate('/criteria')
  }

  return (
    <div style={{ maxWidth: 640, margin: '0 auto' }} className="fade-in">
      <h1 style={h1}>Upload Documents</h1>
      <p style={sub}>Upload the tender and all bidder submissions. Accepts PDF, DOCX, scanned images, and photographs.</p>

      {error && <div style={errBox}>{error}</div>}

      {/* ── Tender ── */}
      <section style={section}>
        <label style={labelStyle}>Tender Document</label>
        <div style={dropZone(!!tender)}>
          {tender
            ? <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 22, marginBottom: 6 }}>✓</div>
                <div style={{ color: '#34d399', fontSize: 13 }}>{tender.filename}</div>
                <div style={{ color: '#475569', fontSize: 11, marginTop: 3 }}>
                  {tender.criteria?.length || 0} criteria extracted
                </div>
              </div>
            : <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 28, opacity: 0.3, marginBottom: 6 }}>📄</div>
                <input type="file" accept=".pdf,.docx,.doc,.jpg,.jpeg,.png"
                  onChange={(e) => setTenderFile(e.target.files[0])}
                  style={{ color: '#94a3b8', fontSize: 12 }} />
                <div style={{ color: '#475569', fontSize: 11, marginTop: 6 }}>PDF, DOCX, JPG, PNG</div>
              </div>
          }
        </div>
        {!tender && (
          <button onClick={handleTenderUpload} disabled={!tenderFile || tenderUploading} style={primaryBtn}>
            {tenderUploading ? <span className="spin" style={{ display: 'inline-block' }}>⟳</span> : 'Upload & Extract Criteria'}
          </button>
        )}
      </section>

      {/* ── Bidders ── */}
      {tender && (
        <section style={section}>
          <label style={labelStyle}>Add Bidder Submissions</label>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 14 }}>
            <input value={bidderName} onChange={(e) => setBidderName(e.target.value)}
              placeholder="Bidder / Company name"
              style={inputStyle} />
            <input ref={bidderFileRef} type="file" multiple
              accept=".pdf,.docx,.doc,.jpg,.jpeg,.png"
              onChange={(e) => setBidderFiles(Array.from(e.target.files))}
              style={{ ...inputStyle, paddingTop: 8 }} />
            <button onClick={handleAddBidder}
              disabled={!bidderName.trim() || !bidderFiles.length || bidderUploading}
              style={secondaryBtn}>
              {bidderUploading ? <span className="spin" style={{ display: 'inline-block' }}>⟳</span> : '+ Add Bidder'}
            </button>
          </div>

          {bidders.map((b, i) => (
            <div key={b.id} style={bidderRow}>
              <span style={{ color: '#475569', fontSize: 11 }}>{i + 1}.</span>
              <span style={{ fontSize: 13, color: '#94a3b8' }}>{b.name}</span>
              <span style={greenTag}>{b.documents?.length || 0} doc{b.documents?.length !== 1 ? 's' : ''}</span>
            </div>
          ))}
        </section>
      )}

      {/* ── Next ── */}
      {tender && bidders.length > 0 && (
        <button onClick={handleNext} style={{ ...primaryBtn, marginTop: 8, background: 'linear-gradient(135deg,#3b82f6,#06b6d4)', border: 'none' }}>
          Review Criteria →
        </button>
      )}
    </div>
  )
}

/* ── Styles ── */
const h1 = { fontFamily: 'Syne, sans-serif', fontSize: 28, fontWeight: 800, letterSpacing: '-0.03em', marginBottom: 8, color: '#f1f5f9' }
const sub = { color: '#64748b', fontSize: 13, lineHeight: 1.6, marginBottom: 28 }
const section = { marginBottom: 28 }
const labelStyle = { display: 'block', fontSize: 11, color: '#64748b', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 10 }
const dropZone = (done) => ({
  border: `1px dashed ${done ? 'rgba(16,185,129,0.4)' : 'rgba(255,255,255,0.1)'}`,
  borderRadius: 10, padding: '28px 20px',
  background: done ? 'rgba(16,185,129,0.04)' : 'rgba(255,255,255,0.02)',
  marginBottom: 12,
})
const primaryBtn = { width: '100%', padding: '11px 20px', borderRadius: 8, border: '1px solid rgba(59,130,246,0.4)', background: 'rgba(59,130,246,0.1)', color: '#60a5fa', fontSize: 13, cursor: 'pointer', fontFamily: 'inherit', letterSpacing: '0.04em', fontWeight: 600 }
const secondaryBtn = { padding: '9px 16px', borderRadius: 7, border: '1px solid rgba(255,255,255,0.1)', background: 'rgba(255,255,255,0.04)', color: '#94a3b8', fontSize: 12, cursor: 'pointer', fontFamily: 'inherit' }
const inputStyle = { padding: '9px 12px', borderRadius: 7, border: '1px solid rgba(255,255,255,0.1)', background: 'rgba(255,255,255,0.03)', color: '#e2e8f0', fontSize: 13, fontFamily: 'inherit', outline: 'none', width: '100%' }
const bidderRow = { display: 'flex', alignItems: 'center', gap: 10, padding: '9px 14px', borderRadius: 8, border: '1px solid rgba(255,255,255,0.06)', background: 'rgba(255,255,255,0.02)', marginBottom: 6 }
const greenTag = { marginLeft: 'auto', fontSize: 10, color: '#34d399', background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.2)', borderRadius: 4, padding: '2px 8px' }
const errBox = { marginBottom: 16, padding: '10px 14px', borderRadius: 8, border: '1px solid rgba(239,68,68,0.3)', background: 'rgba(239,68,68,0.08)', color: '#f87171', fontSize: 13 }
