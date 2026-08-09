import { Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom'
import { useState } from 'react'
import {
  Shield, LayoutDashboard, Upload, ListChecks, BarChart3,
  FileText, LogOut, X, ChevronRight, MessageSquare, Layers
} from 'lucide-react'

import Landing from './pages/Landing'
import Login, { Register } from './pages/Login'
import Dashboard from './pages/Dashboard'
import UploadPage from './pages/Upload'
import Criteria from './pages/Criteria'
import Evaluation from './pages/Evaluation'
import Report from './pages/Report'
import TenderChat from './pages/TenderChat'
import Templates from './pages/Templates'
import useTenderStore, { useAuthStore } from './store/useTenderStore'

function Protected({ children }) {
  const token = useAuthStore(s => s.accessToken)
  if (!token) return <Navigate to="/login" replace />
  return children
}

const STEP_PATHS = ['/app', '/app/criteria', '/app/evaluation', '/app/audit']

function Sidebar({ onLogout }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { tender, bidders, report, reset } = useTenderStore()
  const user = useAuthStore(s => s.user)

  const NAV_TOP = [
    { path:'/dashboard',     label:'Dashboard',  icon:LayoutDashboard },
    { path:'/app/templates', label:'Templates',  icon:Layers },
  ]

  const NAV_WORKFLOW = [
    { path:'/app',             label:'Upload',     icon:Upload,       done:!!tender },
    { path:'/app/criteria',    label:'Criteria',   icon:ListChecks,   done:!!(tender?.criteria?.length) },
    { path:'/app/chat',        label:'Ask Tender', icon:MessageSquare,done:false },
    { path:'/app/evaluation',  label:'Evaluation', icon:BarChart3,    done:!!report },
    { path:'/app/audit',       label:'Audit Trail',icon:FileText,     done:!!report },
  ]

  const stepIdx = STEP_PATHS.indexOf(location.pathname)
  const sessionProgress = [tender, tender?.criteria?.length, report, report].filter(Boolean).length

  return (
    <aside style={{ width:228, flexShrink:0, background:'var(--bg-surface)', borderRight:'1px solid var(--border-faint)', display:'flex', flexDirection:'column', position:'sticky', top:0, height:'100vh' }}>
      <div style={{ padding:'20px 18px 16px', borderBottom:'1px solid var(--border-faint)', cursor:'pointer' }} onClick={() => navigate('/dashboard')}>
        <div style={{ display:'flex', alignItems:'center', gap:10 }}>
          <div style={{ width:32, height:32, background:'linear-gradient(135deg,#3b82f6,#8b5cf6)', borderRadius:9, display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0, boxShadow:'0 4px 12px rgba(59,130,246,0.3)' }}>
            <Shield size={16} color="white" />
          </div>
          <div>
            <div style={{ fontFamily:'Syne, sans-serif', fontWeight:800, fontSize:15, letterSpacing:'-0.03em', color:'var(--text-primary)' }}>
              TenderSense<span style={{ color:'#3b82f6' }}>AI</span>
            </div>
            <div style={{ fontSize:10, color:'var(--text-muted)', letterSpacing:'0.04em' }}>v4.0</div>
          </div>
        </div>
      </div>

      <nav style={{ flex:1, padding:'12px 10px', display:'flex', flexDirection:'column', gap:2, overflowY:'auto' }}>
        {NAV_TOP.map(({ path, label, icon:Icon }) => (
          <NavItem key={path} path={path} label={label} Icon={Icon} location={location} navigate={navigate} />
        ))}

        <div style={{ fontSize:10, color:'var(--text-dim)', fontWeight:700, letterSpacing:'0.08em', padding:'12px 12px 6px', textTransform:'uppercase' }}>Workflow</div>

        {NAV_WORKFLOW.map(({ path, label, icon:Icon, done }) => (
          <NavItem key={path} path={path} label={label} Icon={Icon} location={location} navigate={navigate} done={done} />
        ))}

        {tender && (
          <div style={{ margin:'12px 10px 0', padding:'12px 14px', borderRadius:10, background:'rgba(59,130,246,0.05)', border:'1px solid rgba(59,130,246,0.1)' }}>
            <div style={{ fontSize:10, color:'var(--text-muted)', fontWeight:700, letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:8 }}>Session</div>
            <div className="progress-track" style={{ marginBottom:6 }}>
              <div className="progress-fill" style={{ width:`${sessionProgress * 25}%` }} />
            </div>
            <div style={{ display:'flex', justifyContent:'space-between', fontSize:10, color:'var(--text-muted)' }}>
              <span>{tender.criteria?.length || 0} criteria</span>
              <span>{bidders.length} bidders</span>
            </div>
          </div>
        )}
      </nav>

      <div style={{ padding:'10px', borderTop:'1px solid var(--border-faint)' }}>
        {tender && (
          <button onClick={() => { reset(); navigate('/app') }}
            style={{ display:'flex', alignItems:'center', gap:8, padding:'8px 12px', width:'100%', borderRadius:8, border:'none', background:'rgba(239,68,68,0.06)', color:'#f87171', fontSize:12, cursor:'pointer', fontFamily:'Inter, sans-serif', marginBottom:8, transition:'background 0.15s' }}
            onMouseEnter={e => e.currentTarget.style.background='rgba(239,68,68,0.1)'}
            onMouseLeave={e => e.currentTarget.style.background='rgba(239,68,68,0.06)'}>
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
            onMouseEnter={e => e.currentTarget.style.color='#f87171'}
            onMouseLeave={e => e.currentTarget.style.color='var(--text-muted)'}>
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </aside>
  )
}

function NavItem({ path, label, Icon, location, navigate, done }) {
  const active = location.pathname === path || (path !== '/dashboard' && path !== '/app/templates' && location.pathname.startsWith(path) && path !== '/app')
  const exactActive = location.pathname === path
  const isActive = path === '/app' ? exactActive : active

  return (
    <button onClick={() => navigate(path)}
      style={{ display:'flex', alignItems:'center', gap:10, padding:'9px 12px', borderRadius:8, border:'none', cursor:'pointer', background:isActive?'rgba(59,130,246,0.1)':'transparent', color:isActive?'#60a5fa':'var(--text-muted)', fontSize:13, fontWeight:isActive?600:400, fontFamily:'Inter, sans-serif', textAlign:'left', width:'100%', transition:'all 0.15s', borderLeft:isActive?'2px solid #3b82f6':'2px solid transparent' }}
      onMouseEnter={e => { if(!isActive){e.currentTarget.style.background='rgba(255,255,255,0.03)';e.currentTarget.style.color='var(--text-secondary)'}}}
      onMouseLeave={e => { if(!isActive){e.currentTarget.style.background='transparent';e.currentTarget.style.color='var(--text-muted)'}}}>
      <Icon size={14} />
      <span style={{ flex:1 }}>{label}</span>
      {done && !isActive && <div style={{ width:6, height:6, borderRadius:'50%', background:'#10b981', flexShrink:0 }} />}
    </button>
  )
}

function TopBar() {
  const location = useLocation()
  const TITLES = {
    '/dashboard':'Dashboard', '/app':'Upload Documents', '/app/criteria':'Extracted Criteria',
    '/app/chat':'Tender Q&A', '/app/evaluation':'Evaluation Results',
    '/app/audit':'Audit Trail', '/app/templates':'Templates',
  }
  const crumbs = location.pathname.split('/').filter(Boolean)
  return (
    <div style={{ height:52, borderBottom:'1px solid var(--border-faint)', display:'flex', alignItems:'center', padding:'0 28px', background:'var(--bg-surface)', flexShrink:0 }}>
      <div style={{ display:'flex', alignItems:'center', gap:6, fontSize:13, color:'var(--text-muted)' }}>
        <span>TenderSense</span>
        {crumbs.map((c, i) => (
          <span key={i} style={{ display:'flex', alignItems:'center', gap:6 }}>
            <ChevronRight size={13} />
            <span style={{ color:i===crumbs.length-1?'var(--text-primary)':'var(--text-muted)', fontWeight:i===crumbs.length-1?600:400, textTransform:'capitalize' }}>
              {c==='app'?'Upload':c==='chat'?'Ask Tender':c}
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
        <main style={{ flex:1, overflowY:'auto', padding:'28px 32px' }}>
          {children}
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/"                element={<Landing />} />
      <Route path="/login"           element={<Login />} />
      <Route path="/register"        element={<Register />} />

      <Route path="/dashboard"       element={<Protected><AppShell><Dashboard /></AppShell></Protected>} />
      <Route path="/app"             element={<Protected><AppShell><UploadPage /></AppShell></Protected>} />
      <Route path="/app/criteria"    element={<Protected><AppShell><Criteria /></AppShell></Protected>} />
      <Route path="/app/chat"        element={<Protected><AppShell><TenderChat /></AppShell></Protected>} />
      <Route path="/app/evaluation"  element={<Protected><AppShell><Evaluation /></AppShell></Protected>} />
      <Route path="/app/audit"       element={<Protected><AppShell><Report /></AppShell></Protected>} />
      <Route path="/app/templates"   element={<Protected><AppShell><Templates /></AppShell></Protected>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
