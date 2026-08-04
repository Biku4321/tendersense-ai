import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Shield, Eye, EyeOff, AlertCircle, CheckCircle } from 'lucide-react'
import { login, register as registerApi } from '../api/client'
import { useAuthStore } from '../store/useTenderStore'

export default function Login() {
  const navigate = useNavigate()
  const setAuth = useAuthStore(s => s.login)
  const [form, setForm] = useState({ email: '', password: '' })
  const [show, setShow] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const set = (k) => (e) => setForm(p => ({ ...p, [k]: e.target.value }))

  const handle = async (e) => {
    e.preventDefault()
    setLoading(true); setError('')
    try {
      const { data: d } = await login(form.email, form.password)
      setAuth({ email: form.email, full_name: d.full_name, role: d.role }, d.access_token, d.refresh_token)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password.')
    } finally { setLoading(false) }
  }

  return (
    <AuthLayout title="Welcome back" sub="Sign in to continue to TenderSense AI">
      <form onSubmit={handle} style={{ display:'flex', flexDirection:'column', gap:18 }}>
        {error && <Alert msg={error} />}
        <Field label="Email address">
          <input className="input" type="email" placeholder="you@agency.gov.in" value={form.email} onChange={set('email')} required autoComplete="email" />
        </Field>
        <Field label="Password">
          <div style={{ position:'relative' }}>
            <input className="input" type={show?'text':'password'} placeholder="Your password" value={form.password} onChange={set('password')} required style={{ paddingRight:44 }} autoComplete="current-password" />
            <button type="button" onClick={() => setShow(p=>!p)} style={{ position:'absolute', right:12, top:'50%', transform:'translateY(-50%)', background:'none', border:'none', cursor:'pointer', color:'var(--text-muted)', padding:4, borderRadius:4 }}>
              {show ? <EyeOff size={15}/> : <Eye size={15}/>}
            </button>
          </div>
        </Field>
        <button type="submit" className="btn btn-primary" disabled={loading} style={{ padding:'12px', marginTop:4 }}>
          {loading ? <span className="spin">⟳</span> : 'Sign in →'}
        </button>
        <p style={{ textAlign:'center', fontSize:13, color:'var(--text-muted)' }}>
          No account? <Link to="/register" style={{ color:'#60a5fa', fontWeight:600 }}>Create one free</Link>
        </p>
      </form>
    </AuthLayout>
  )
}

export function Register() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ email:'', full_name:'', password:'', role:'evaluator' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const set = (k) => (e) => setForm(p => ({ ...p, [k]: e.target.value }))

  const handle = async (e) => {
    e.preventDefault()
    setLoading(true); setError('')
    try {
      await registerApi(form)
      setDone(true)
      setTimeout(() => navigate('/login'), 2000)
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed.')
    } finally { setLoading(false) }
  }

  return (
    <AuthLayout title="Create account" sub="Start evaluating tenders with AI — free">
      {done ? (
        <div style={{ textAlign:'center', padding:'24px 0' }}>
          <CheckCircle size={48} color="#10b981" style={{ margin:'0 auto 16px' }} />
          <div style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, marginBottom:8 }}>Account created!</div>
          <div style={{ fontSize:13, color:'var(--text-muted)' }}>Redirecting to sign in…</div>
        </div>
      ) : (
        <form onSubmit={handle} style={{ display:'flex', flexDirection:'column', gap:16 }}>
          {error && <Alert msg={error} />}
          <Field label="Full name">
            <input className="input" placeholder="Your full name" value={form.full_name} onChange={set('full_name')} required />
          </Field>
          <Field label="Email address">
            <input className="input" type="email" placeholder="you@agency.gov.in" value={form.email} onChange={set('email')} required />
          </Field>
          <Field label="Password">
            <input className="input" type="password" placeholder="Min 8 characters" value={form.password} onChange={set('password')} required minLength={8} />
            <div style={{ fontSize:11, color:'var(--text-muted)', marginTop:5 }}>
              {form.password.length > 0 && (
                <span style={{ color: form.password.length >= 8 ? '#10b981' : '#f87171' }}>
                  {form.password.length >= 8 ? '✓ Strong enough' : `${8 - form.password.length} more characters needed`}
                </span>
              )}
            </div>
          </Field>
          <Field label="Role">
            <select className="input" value={form.role} onChange={set('role')} style={{ cursor:'pointer' }}>
              <option value="evaluator">Evaluator — upload, evaluate, download reports</option>
              <option value="viewer">Viewer — read-only access to reports</option>
            </select>
          </Field>
          <button type="submit" className="btn btn-primary" disabled={loading} style={{ padding:'12px', marginTop:4 }}>
            {loading ? <span className="spin">⟳</span> : 'Create account →'}
          </button>
          <p style={{ textAlign:'center', fontSize:13, color:'var(--text-muted)' }}>
            Have an account? <Link to="/login" style={{ color:'#60a5fa', fontWeight:600 }}>Sign in</Link>
          </p>
        </form>
      )}
    </AuthLayout>
  )
}

function AuthLayout({ title, sub, children }) {
  return (
    <div className="grid-bg" style={{ minHeight:'100vh', display:'flex', alignItems:'center', justifyContent:'center', padding:24, position:'relative', overflow:'hidden' }}>
      <div style={{ position:'absolute', top:'15%', left:'25%', width:500, height:500, background:'radial-gradient(circle, rgba(59,130,246,0.06), transparent 65%)', borderRadius:'50%', pointerEvents:'none', animation:'blob-morph 12s ease-in-out infinite' }} />
      <div style={{ position:'absolute', bottom:'15%', right:'20%', width:400, height:400, background:'radial-gradient(circle, rgba(139,92,246,0.05), transparent 65%)', borderRadius:'50%', pointerEvents:'none' }} />
      <div className="fade-up" style={{ width:'100%', maxWidth:420, position:'relative' }}>
        {/* Logo */}
        <div style={{ display:'flex', alignItems:'center', justifyContent:'center', gap:10, marginBottom:40 }}>
          <div style={{ width:38, height:38, background:'linear-gradient(135deg,#3b82f6,#8b5cf6)', borderRadius:10, display:'flex', alignItems:'center', justifyContent:'center', boxShadow:'0 6px 20px rgba(59,130,246,0.35)' }}>
            <Shield size={19} color="white" />
          </div>
          <span style={{ fontFamily:'Syne, sans-serif', fontWeight:800, fontSize:21, letterSpacing:'-0.03em' }}>
            TenderSense<span style={{ color:'#3b82f6' }}>AI</span>
          </span>
        </div>
        <div className="glass" style={{ padding:'36px 32px' }}>
          <h1 style={{ fontFamily:'Syne, sans-serif', fontSize:24, fontWeight:800, letterSpacing:'-0.03em', marginBottom:6, color:'var(--text-primary)' }}>{title}</h1>
          <p style={{ fontSize:13.5, color:'var(--text-muted)', marginBottom:28, lineHeight:1.5 }}>{sub}</p>
          {children}
        </div>
        <p style={{ textAlign:'center', fontSize:11.5, color:'var(--text-dim)', marginTop:20 }}>
          Protected by JWT authentication · Data encrypted at rest
        </p>
      </div>
    </div>
  )
}

function Field({ label, children }) {
  return (
    <div>
      <label style={{ display:'block', fontSize:12, fontWeight:600, color:'var(--text-secondary)', marginBottom:7, letterSpacing:'0.01em' }}>{label}</label>
      {children}
    </div>
  )
}

function Alert({ msg }) {
  return (
    <div style={{ display:'flex', gap:10, alignItems:'flex-start', padding:'11px 14px', borderRadius:8, background:'rgba(239,68,68,0.07)', border:'1px solid rgba(239,68,68,0.22)', color:'#f87171', fontSize:13, lineHeight:1.4 }}>
      <AlertCircle size={15} style={{ marginTop:1, flexShrink:0 }} />
      {msg}
    </div>
  )
}
