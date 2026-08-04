import { Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom'
import { useState, useEffect } from 'react'
import {
  Shield, LayoutDashboard, Upload, ListChecks, BarChart3,
  FileText, LogOut, X, ChevronRight, Bell, Settings
} from 'lucide-react'

import Landing from './pages/Landing'
import Login, { Register } from './pages/Login'
import Dashboard from './pages/Dashboard'
import UploadPage from './pages/Upload'
import Criteria from './pages/Criteria'
import Evaluation from './pages/Evaluation'
import Report from './pages/Report'
import useTenderStore, { useAuthStore } from './store/useTenderStore'
import ToastContainer from './components/ui/Toast'
import { useToast } from './hooks/useToast'

// Global toast context
import { createContext, useContext } from 'react'
export const ToastCtx = createContext({ success: ()=>{}, error: ()=>{}, info: ()=>{} })
export const useGlobalToast = () => useContext(ToastCtx)

function Protected({ children }) {
  const token = useAuthStore(s => s.accessToken)
  if (!token) return <Navigate to="/login" replace />
  return children
}

const NAV = [
  { path: '/dashboard',       label: 'Dashboard',   icon: LayoutDashboard, always: true },
  { path: '/app',             label: 'Upload',       icon: Upload },
  { path: '/app/criteria',    label: 'Criteria',     icon: ListChecks },
  { path: '/app/evaluation',  label: 'Evaluation',   icon: BarChart3 },
  { path: '/app/audit',       label: 'Audit Trail',  icon: FileText },
]

const STEP_ORDER = ['/app', '/app/criteria', '/app/evaluation', '/app/audit']

function Sidebar({ onLogout }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { tender, bidders, report, reset } = useTenderStore()
  const user = useAuthStore(s => s.user)

  const currentStepIdx = STEP_ORDER.indexOf(location.pathname)

  return (
    <aside style={{
      width: 230, flexShrink: 0,
      background: 'var(--bg-surface)',
      borderRight: '1px solid var(--border-faint)',
      display: 'flex', flexDirection: 'column',
      position: 'sticky', top: 0, height: '100vh',
    }}>
      {/* Logo */}
      <div style={{ padding: '22px 20px 18px', borderBottom: '1px solid var(--border-faint)', cursor: 'pointer' }} onClick={() => navigate('/dashboard')}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 32, height: 32, background: 'linear-gradient(135deg,#3b82f6,#8b5cf6)', borderRadius: 9, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, boxShadow: '0 4px 12px rgba(59,130,246,0.3)' }}>
            <Shield size={16} color="white" />
          </div>
          <div>
            <span style={{ fontFamily: 'Syne, sans-serif', fontWeight: 800, fontSize: 15, letterSpacing: '-0.03em', color: 'var(--text-primary)' }}>
              TenderSense<span style={{ color: '#3b82f6' }}>AI</span>
            </span>
            <div style={{ fontSize: 10, color: 'var(--text-muted)', letterSpacing: '0.05em', marginTop: 1 }}>v3.0</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex: 1, padding: '14px 10px', display: 'flex', flexDirection: 'column', gap: 2, overflowY: 'auto' }}>
        {/* Main nav */}
        <div style={{ fontSize: 10, color: 'var(--text-dim)', fontWeight: 700, letterSpacing: '0.08em', padding: '4px 12px 8px', textTransform: 'uppercase' }}>Navigation</div>
        <NavBtn path="/dashboard" label="Dashboard" Icon={LayoutDashboard} location={location} navigate={navigate} />

        <div style={{ fontSize: 10, color: 'var(--text-dim)', fontWeight: 700, letterSpacing: '0.08em', padding: '12px 12px 8px', textTransform: 'uppercase', marginTop: 4 }}>Workflow</div>
        {[
          { path: '/app',            label: 'Upload Docs',  Icon: Upload,       step: 0, done: !!tender },
          { path: '/app/criteria',   label: 'Criteria',     Icon: ListChecks,   step: 1, done: !!tender?.criteria?.length },
          { path: '/app/evaluation', label: 'Evaluation',   Icon: BarChart3,    step: 2, done: !!report },
          { path: '/app/audit',      label: 'Audit Trail',  Icon: FileText,     step: 3, done: !!report },
        ].map(({ path, label, Icon, step, done }) => {
          const active = location.pathname === path || (path !== '/dashboard' && location.pathname.startsWith(path) && path !== '/app')
          const isApp = path === '/app' && location.pathname === '/app'
          const finalActive = active || isApp
          return (
            <button key={path} onClick={() => navigate(path)}
              style={{ display:'flex', alignItems:'center', gap:10, padding:'9px 12px', borderRadius:8, border:'none', cursor:'pointer', background:finalActive?'rgba(59,130,246,0.1)':'transparent', color:finalActive?'#60a5fa':'var(--text-muted)', fontSize:13, fontWeight:finalActive?600:400, fontFamily:'Inter,sans-serif', textAlign:'left', width:'100%', transition:'all 0.15s', borderLeft:finalActive?'2px solid #3b82f6':'2px solid transparent' }}
              onMouseEnter={e=>{if(!finalActive){e.currentTarget.style.background='rgba(255,255,255,0.03)';e.currentTarget.style.color='var(--text-secondary)'}}}
              onMouseLeave={e=>{if(!finalActive){e.currentTarget.style.background='transparent';e.currentTarget.style.color='var(--text-muted)'}}}>
              <Icon size={14} />
              <span style={{ flex: 1 }}>{label}</span>
              {done && !finalActive && <div style={{ width:6, height:6, borderRadius:'50%', background:'#10b981', flexShrink:0 }} />}
            </button>
          )
        })}

        {/* Progress indicator */}
        {tender && (
          <div style={{ margin: '16px 12px 0', padding: '14px', borderRadius: 10, background: 'rgba(59,130,246,0.05)', border: '1px solid rgba(59,130,246,0.1)' }}>
            <div style={{ fontSize: 10, color: 'var(--text-muted)', fontWeight: 700, letterSpacing: '0.07em', marginBottom: 10, textTransform: 'uppercase' }}>Session progress</div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${[tender, tender?.criteria?.length, report, report].filter(Boolean).length * 25}%` }} />
            </div>
            <div style={{ display:'flex', justifyContent:'space-between', marginTop:6, fontSize:10, color:'var(--text-muted)' }}>
              <span>{tender.criteria?.length || 0} criteria</span>
              <span>{bidders.length} bidders</span>
            </div>
          </div>
        )}
      </nav>

      {/* Bottom section */}
      <div style={{ padding: '10px', borderTop: '1px solid var(--border-faint)' }}>
        {tender && (
          <button onClick={() => { reset(); navigate('/app') }}
            style={{ display:'flex', alignItems:'center', gap:8, padding:'8px 12px', width:'100%', borderRadius:8, border:'none', background:'rgba(239,68,68,0.06)', color:'#f87171', fontSize:12, cursor:'pointer', fontFamily:'Inter,sans-serif', marginBottom:8, transition:'background 0.15s' }}
            onMouseEnter={e=>e.currentTarget.style.background='rgba(239,68,68,0.1)'}
            onMouseLeave={e=>e.currentTarget.style.background='rgba(239,68,68,0.06)'}>
            <X size={12} /> Reset session
          </button>
        )}
        <div style={{ display:'flex', alignItems:'center', gap:10, padding:'10px 12px', borderRadius:10, background:'var(--bg-raised)' }}>
          <div style={{ width:30, height:30, borderRadius:'50%', background:'linear-gradient(135deg,#3b82f6,#8b5cf6)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:12, fontWeight:700, color:'white', flexShrink:0 }}>
            {user?.full_name?.[0]?.toUpperCase() || 'U'}
          </div>
          <div style={{ flex:1, minWidth:0 }}>
            <div style={{ fontSize:12, fontWeight:600, color:'var(--text-secondary)', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{user?.full_name || 'User'}</div>
            <div style={{ fontSize:10, color:'var(--text-muted)', textTransform:'uppercase', letterSpacing:'0.06em' }}>{user?.role}</div>
          </div>
          <button onClick={onLogout} title="Sign out" style={{ background:'none', border:'none', cursor:'pointer', color:'var(--text-muted)', padding:4, borderRadius:6, transition:'color 0.15s' }}
            onMouseEnter={e=>e.currentTarget.style.color='#f87171'}
            onMouseLeave={e=>e.currentTarget.style.color='var(--text-muted)'}>
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </aside>
  )
}

function NavBtn({ path, label, Icon, location, navigate }) {
  const active = location.pathname === path
  return (
    <button onClick={() => navigate(path)}
      style={{ display:'flex', alignItems:'center', gap:10, padding:'9px 12px', borderRadius:8, border:'none', cursor:'pointer', background:active?'rgba(59,130,246,0.1)':'transparent', color:active?'#60a5fa':'var(--text-muted)', fontSize:13, fontWeight:active?600:400, fontFamily:'Inter,sans-serif', textAlign:'left', width:'100%', transition:'all 0.15s', borderLeft:active?'2px solid #3b82f6':'2px solid transparent' }}
      onMouseEnter={e=>{if(!active){e.currentTarget.style.background='rgba(255,255,255,0.03)';e.currentTarget.style.color='var(--text-secondary)'}}}
      onMouseLeave={e=>{if(!active){e.currentTarget.style.background='transparent';e.currentTarget.style.color='var(--text-muted)'}}}>
      <Icon size={14} /> {label}
    </button>
  )
}

function TopBar() {
  const location = useLocation()
  const PAGE_TITLES = {
    '/dashboard': 'Dashboard',
    '/app': 'Upload Documents',
    '/app/criteria': 'Extracted Criteria',
    '/app/evaluation': 'Evaluation Results',
    '/app/audit': 'Audit Trail',
  }
  const title = PAGE_TITLES[location.pathname] || 'TenderSense AI'
  const crumbs = location.pathname.split('/').filter(Boolean)

  return (
    <div style={{ height:56, borderBottom:'1px solid var(--border-faint)', display:'flex', alignItems:'center', padding:'0 32px', gap:16, background:'var(--bg-surface)', flexShrink:0 }}>
      <div style={{ display:'flex', alignItems:'center', gap:6, fontSize:13, color:'var(--text-muted)' }}>
        <span style={{ color:'var(--text-muted)' }}>TenderSense</span>
        {crumbs.map((c, i) => (
          <span key={i} style={{ display:'flex', alignItems:'center', gap:6 }}>
            <ChevronRight size={13} />
            <span style={{ color: i===crumbs.length-1 ? 'var(--text-primary)' : 'var(--text-muted)', fontWeight: i===crumbs.length-1 ? 600 : 400, textTransform:'capitalize' }}>
              {c === 'app' ? 'Upload' : c}
            </span>
          </span>
        ))}
      </div>
    </div>
  )
}

function AppShell({ children }) {
  const navigate = useNavigate()
  const { logout } = useAuthStore()
  const handleLogout = () => { logout(); navigate('/') }

  return (
    <div style={{ display:'flex', height:'100vh', overflow:'hidden', background:'var(--bg-base)' }}>
      <Sidebar onLogout={handleLogout} />
      <div style={{ flex:1, display:'flex', flexDirection:'column', minWidth:0, overflow:'hidden' }}>
        <TopBar />
        <main style={{ flex:1, overflowY:'auto', padding:'32px 36px' }}>
          {children}
        </main>
      </div>
    </div>
  )
}

export default function App() {
  const toast = useToast()

  return (
    <ToastCtx.Provider value={toast}>
      <Routes>
        <Route path="/"         element={<Landing />} />
        <Route path="/login"    element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/dashboard"       element={<Protected><AppShell><Dashboard /></AppShell></Protected>} />
        <Route path="/app"             element={<Protected><AppShell><UploadPage /></AppShell></Protected>} />
        <Route path="/app/criteria"    element={<Protected><AppShell><Criteria /></AppShell></Protected>} />
        <Route path="/app/evaluation"  element={<Protected><AppShell><Evaluation /></AppShell></Protected>} />
        <Route path="/app/audit"       element={<Protected><AppShell><Report /></AppShell></Protected>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <ToastContainer toasts={toast.toasts} />
    </ToastCtx.Provider>
  )
}
