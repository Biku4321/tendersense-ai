import { useNavigate } from 'react-router-dom'
import useTenderStore from '../store/useTenderStore'
import CriterionCard from '../components/CriterionCard'

export default function Criteria() {
  const navigate = useNavigate()
  const { tender, bidders, setStep } = useTenderStore()

  if (!tender) {
    return <div style={{ color: '#64748b', fontSize: 13 }}>No tender loaded. <span style={{ color: '#60a5fa', cursor: 'pointer' }} onClick={() => navigate('/')}>Upload one first →</span></div>
  }

  const handleRunEval = () => {
    setStep('evaluate')
    navigate('/evaluation')
  }

  return (
    <div style={{ maxWidth: 780 }} className="fade-in">
      <div style={{ marginBottom: 28 }}>
        <h1 style={h1}>Extracted Criteria</h1>
        <p style={sub}>
          Automatically extracted from <strong style={{ color: '#94a3b8' }}>{tender.filename}</strong> by LLM.
          Confidence: <strong style={{ color: '#34d399' }}>{((tender.extraction_confidence || 0) * 100).toFixed(0)}%</strong>
          {tender.extraction_notes && <span style={{ color: '#64748b' }}> · {tender.extraction_notes}</span>}
        </p>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 24 }}>
        {tender.criteria?.map((c, i) => <CriterionCard key={c.id} criterion={c} index={i} />)}
      </div>

      <div style={infoBar}>
        <span>{tender.criteria?.filter(c => c.mandatory).length} mandatory</span>
        <span style={{ color: '#334155' }}>·</span>
        <span>{tender.criteria?.filter(c => !c.mandatory).length} optional</span>
        <span style={{ color: '#334155' }}>·</span>
        <span>{bidders.length} bidder{bidders.length !== 1 ? 's' : ''} ready</span>
        <button onClick={handleRunEval} style={runBtn}>
          Run Evaluation →
        </button>
      </div>
    </div>
  )
}

const h1 = { fontFamily: 'Syne, sans-serif', fontSize: 28, fontWeight: 800, letterSpacing: '-0.03em', marginBottom: 8, color: '#f1f5f9' }
const sub = { color: '#64748b', fontSize: 13, lineHeight: 1.6 }
const infoBar = { display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px', borderRadius: 8, border: '1px solid rgba(255,255,255,0.06)', background: 'rgba(255,255,255,0.02)', fontSize: 12, color: '#64748b' }
const runBtn = { marginLeft: 'auto', padding: '8px 18px', borderRadius: 7, border: 'none', background: 'linear-gradient(135deg,#3b82f6,#06b6d4)', color: 'white', fontSize: 12, fontWeight: 700, cursor: 'pointer', fontFamily: 'inherit', letterSpacing: '0.04em' }
