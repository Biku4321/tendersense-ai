import { Routes, Route, useNavigate, useLocation } from 'react-router-dom'
import Upload from './pages/Upload'
import Criteria from './pages/Criteria'
import Evaluation from './pages/Evaluation'
import Report from './pages/Report'
import useTenderStore from './store/useTenderStore'

const STEPS = [
  { path: '/',           label: 'Upload',     id: 'upload' },
  { path: '/criteria',   label: 'Criteria',   id: 'criteria' },
  { path: '/evaluation', label: 'Evaluation', id: 'evaluate' },
  { path: '/audit',      label: 'Audit Trail',id: 'report' },
]

export default function App() {
  const navigate = useNavigate()
  const location = useLocation()
  const { tender, reset } = useTenderStore()

  return (
    <div style={{ fontFamily: "'DM Mono','Fira Code',monospace", background: '#0a0d12', minHeight: '100vh', color: '#e2e8f0' }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@300;400;500&family=Syne:wght@400;600;700;800&display=swap');
      `}</style>

      {/* Header */}
      <header style={{
        borderBottom: '1px solid rgba(255,255,255,0.06)',
        background: 'rgba(10,13,18,0.97)',
        backdropFilter: 'blur(12px)',
        position: 'sticky', top: 0, zIndex: 50,
      }}>
        <div style={{ maxWidth: 1200, margin: '0 auto', padding: '0 24px', height: 56, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          {/* Logo */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer' }} onClick={() => navigate('/')}>
            <div style={{ width: 28, height: 28, background: 'linear-gradient(135deg,#3b82f6,#06b6d4)', borderRadius: 6, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <span style={{ fontSize: 13, fontWeight: 700, fontFamily: 'Syne, sans-serif' }}>T</span>
            </div>
            <span style={{ fontFamily: 'Syne, sans-serif', fontWeight: 700, fontSize: 16, letterSpacing: '-0.02em' }}>
              TenderSense<span style={{ color: '#3b82f6' }}>AI</span>
            </span>
            <span style={{ marginLeft: 6, fontSize: 10, color: '#475569', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 4, padding: '2px 7px', letterSpacing: '0.08em' }}>
              CRPF PROCUREMENT
            </span>
          </div>

          {/* Nav */}
          <nav style={{ display: 'flex', gap: 2 }}>
            {STEPS.map((s) => {
              const active = location.pathname === s.path
              return (
                <button key={s.id} onClick={() => navigate(s.path)}
                  style={{
                    padding: '6px 14px', borderRadius: 6, border: 'none', cursor: 'pointer',
                    fontSize: 12, fontFamily: 'inherit', letterSpacing: '0.04em',
                    background: active ? 'rgba(59,130,246,0.15)' : 'transparent',
                    color: active ? '#60a5fa' : '#64748b',
                    borderBottom: active ? '1px solid #3b82f6' : '1px solid transparent',
                    transition: 'all 0.15s',
                  }}>
                  {s.label}
                </button>
              )
            })}
          </nav>

          {/* Reset */}
          {tender && (
            <button onClick={reset} style={{ fontSize: 11, color: '#475569', background: 'none', border: 'none', cursor: 'pointer', fontFamily: 'inherit', letterSpacing: '0.04em' }}>
              ↺ Reset
            </button>
          )}
        </div>
      </header>

      {/* Main content */}
      <main style={{ maxWidth: 1200, margin: '0 auto', padding: '36px 24px' }}>
        <Routes>
          <Route path="/"           element={<Upload />} />
          <Route path="/criteria"   element={<Criteria />} />
          <Route path="/evaluation" element={<Evaluation />} />
          <Route path="/audit"      element={<Report />} />
        </Routes>
      </main>
    </div>
  )
}
