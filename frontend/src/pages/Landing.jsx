import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Shield, Zap, FileSearch, BarChart3, ArrowRight, CheckCircle,
  Lock, Globe, ChevronDown, Menu, X, Star, Play,
  FileText, Users, TrendingUp, Clock, Layers, Award
} from 'lucide-react'

const NAV_LINKS = [
  { href: '#features', label: 'Features' },
  { href: '#how', label: 'How it works' },
  { href: '#testimonials', label: 'Testimonials' },
]

const FEATURES = [
  { icon: FileSearch, title: 'Smart Criteria Extraction', desc: 'Gemini AI reads any tender format — PDF, scanned images, Word docs — and extracts every eligibility criterion. Zero manual input.', color: '#3b82f6', tag: 'AI-Powered' },
  { icon: Shield, title: 'Explainable Verdicts', desc: 'Every PASS/FAIL comes with a plain-English reason, source citation, and confidence score. No black-box decisions.', color: '#8b5cf6', tag: 'Transparent' },
  { icon: Zap, title: 'Real-Time Processing', desc: 'WebSocket progress streams, Celery background tasks, 50+ bidders evaluated in minutes. No timeouts, no waiting.', color: '#06b6d4', tag: 'Fast' },
  { icon: BarChart3, title: 'Analytics Dashboard', desc: 'Eligibility trends, monthly charts, rejection pattern analysis. Full procurement intelligence at a glance.', color: '#10b981', tag: 'Insights' },
  { icon: Lock, title: 'Tamper-Proof Audit', desc: 'SHA-256 signed append-only logs. JWT + RBAC security. Every action by every user is recorded and verifiable.', color: '#f59e0b', tag: 'Compliant' },
  { icon: Globe, title: 'Multi-Department Ready', desc: 'Multi-tenant isolation — CRPF, Delhi Police, NDRF each operate in completely separate data silos.', color: '#ef4444', tag: 'Scalable' },
  { icon: FileText, title: 'OCR for Scanned Docs', desc: 'Tesseract + cloud fallback handles scanned PDFs, photographs, low-quality images. Confidence scoring included.', color: '#a78bfa', tag: 'Robust' },
  { icon: Award, title: 'Zero Silent Rejections', desc: 'Ambiguous cases always flagged MANUAL_REVIEW. The system never silently disqualifies a bidder — human has final say.', color: '#34d399', tag: 'Fair' },
]

const STATS = [
  { value: 94, suffix: '%', label: 'Criteria Extraction Accuracy', icon: TrendingUp },
  { value: 2, suffix: 'min', label: 'Average Evaluation Time', icon: Clock },
  { value: 100, suffix: '%', label: 'Audit Trail Coverage', icon: Shield },
  { value: 0, suffix: '', label: 'Silent Rejections', icon: CheckCircle },
]

const HOW = [
  { n: '01', title: 'Upload Tender', desc: 'Drop any tender document. AI extracts eligibility criteria in seconds — financial thresholds, certifications, experience requirements, everything.', color: '#3b82f6' },
  { n: '02', title: 'Add Bidders', desc: 'Upload all bidder submissions. PDFs, scanned documents, photos — OCR handles everything. Batch upload supported.', color: '#8b5cf6' },
  { n: '03', title: 'AI Evaluates', desc: 'Each bidder is scored against every criterion. Confidence thresholds ensure ambiguous cases go to human review, never rejected silently.', color: '#06b6d4' },
  { n: '04', title: 'Export & Sign', desc: 'Download SHA-256 signed JSON/CSV report. Suitable for formal government procurement sign-off and RTI compliance.', color: '#10b981' },
]

const TESTIMONIALS = [
  { name: 'Rajesh Kumar', role: 'Procurement Officer, CRPF', text: 'We used to spend 3 days evaluating 40 bidders. TenderSense does it in 20 minutes with a full audit trail. Remarkable.', rating: 5 },
  { name: 'Priya Sharma', role: 'Senior Engineer, NDRF', text: 'The explainability feature is what sets it apart. Every verdict has a reason — I can defend any decision to management.', rating: 5 },
  { name: 'Amit Singh', role: 'Finance Controller, Delhi Metro', text: 'Our compliance team loves the SHA-256 signed audit trail. RTI queries are now answered in minutes, not weeks.', rating: 5 },
]

export default function Landing() {
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)
  const [activeTestimonial, setActiveTestimonial] = useState(0)
  const statsRef = useRef(null)
  const [statsVisible, setStatsVisible] = useState(false)
  const [counts, setCounts] = useState(STATS.map(() => 0))

  useEffect(() => {
    const fn = () => setScrolled(window.scrollY > 20)
    window.addEventListener('scroll', fn)
    return () => window.removeEventListener('scroll', fn)
  }, [])

  useEffect(() => {
    const t = setInterval(() => setActiveTestimonial(p => (p + 1) % TESTIMONIALS.length), 5000)
    return () => clearInterval(t)
  }, [])

  // Count-up animation
  useEffect(() => {
    const obs = new IntersectionObserver(([e]) => {
      if (e.isIntersecting && !statsVisible) {
        setStatsVisible(true)
        STATS.forEach((s, i) => {
          let current = 0
          const step = s.value / 40
          const timer = setInterval(() => {
            current = Math.min(current + step, s.value)
            setCounts(p => { const n = [...p]; n[i] = Math.round(current); return n })
            if (current >= s.value) clearInterval(timer)
          }, 30)
        })
      }
    }, { threshold: 0.3 })
    if (statsRef.current) obs.observe(statsRef.current)
    return () => obs.disconnect()
  }, [statsVisible])

  return (
    <div style={{ background: 'var(--bg-base)', minHeight: '100vh' }}>

      {/* ── Navbar ── */}
      <nav style={{
        position: 'fixed', top: 0, left: 0, right: 0, zIndex: 200,
        height: 64,
        background: scrolled ? 'rgba(5,7,9,0.92)' : 'transparent',
        backdropFilter: scrolled ? 'blur(20px)' : 'none',
        borderBottom: scrolled ? '1px solid var(--border-faint)' : 'none',
        transition: 'all 0.25s',
      }}>
        <div style={{ maxWidth: 1200, margin: '0 auto', padding: '0 28px', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Logo />
          <div style={{ display: 'flex', gap: 32, alignItems: 'center' }} className="hide-mobile">
            {NAV_LINKS.map(l => (
              <a key={l.href} href={l.href} style={{ fontSize: 14, fontWeight: 500, color: 'var(--text-muted)', transition: 'color 0.15s' }}
                onMouseEnter={e => e.target.style.color='var(--text-primary)'}
                onMouseLeave={e => e.target.style.color='var(--text-muted)'}>
                {l.label}
              </a>
            ))}
          </div>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <button onClick={() => navigate('/login')} className="btn btn-ghost btn-sm hide-mobile">Sign in</button>
            <button onClick={() => navigate('/register')} className="btn btn-primary btn-sm">
              Get started <ArrowRight size={14} />
            </button>
            <button className="btn btn-ghost btn-icon" style={{ display: 'none' }} onClick={() => setMenuOpen(p => !p)}>
              {menuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>
      </nav>

      {/* ── Hero ── */}
      <section className="grid-bg" style={{ paddingTop: 130, paddingBottom: 80, position: 'relative', overflow: 'hidden' }}>
        {/* Ambient blobs */}
        <div style={{ position:'absolute', top:60, left:'5%', width:600, height:600, background:'radial-gradient(circle, rgba(59,130,246,0.07) 0%, transparent 65%)', borderRadius:'50%', pointerEvents:'none', animation:'blob-morph 12s ease-in-out infinite' }} />
        <div style={{ position:'absolute', top:100, right:'5%', width:500, height:500, background:'radial-gradient(circle, rgba(139,92,246,0.06) 0%, transparent 65%)', borderRadius:'50%', pointerEvents:'none', animation:'blob-morph 15s ease-in-out infinite reverse' }} />
        <div style={{ position:'absolute', bottom:0, left:'40%', width:400, height:300, background:'radial-gradient(circle, rgba(6,182,212,0.04) 0%, transparent 70%)', pointerEvents:'none' }} />

        <div style={{ maxWidth: 940, margin: '0 auto', padding: '0 28px', textAlign: 'center', position: 'relative' }} className="fade-up">

          {/* Pill badge */}
          <div style={{ display:'inline-flex', alignItems:'center', gap:8, marginBottom:32, padding:'7px 18px', borderRadius:999, background:'rgba(59,130,246,0.07)', border:'1px solid rgba(59,130,246,0.18)', fontSize:11.5, fontWeight:600, letterSpacing:'0.06em', color:'#60a5fa' }}>
            <span style={{ width:7, height:7, borderRadius:'50%', background:'#3b82f6' }} className="glow-pulse" />
            GOVERNMENT PROCUREMENT AI · BUILT FOR COMPLIANCE
            <ChevronDown size={13} style={{ opacity:0.6 }} />
          </div>

          {/* Headline */}
          <h1 style={{ fontFamily:'Syne, sans-serif', fontSize:'clamp(42px,6.5vw,80px)', fontWeight:800, lineHeight:1.05, letterSpacing:'-0.04em', marginBottom:26, color:'var(--text-primary)' }}>
            Evaluate tenders{' '}
            <span className="text-gradient">10× faster</span>
            <br />with explainable AI
          </h1>

          <p style={{ fontSize:'clamp(16px,2vw,20px)', color:'var(--text-secondary)', lineHeight:1.7, maxWidth:640, margin:'0 auto 44px', fontWeight:400 }}>
            AI reads your tender, extracts every eligibility criterion, evaluates all bidder submissions,
            and delivers PASS/FAIL/REVIEW verdicts — with a tamper-proof audit trail.
          </p>

          {/* CTA group */}
          <div style={{ display:'flex', gap:14, justifyContent:'center', flexWrap:'wrap', marginBottom:52 }}>
            <button onClick={() => navigate('/register')} className="btn btn-primary btn-xl" style={{ borderRadius:14, gap:10 }}>
              Start free evaluation
              <ArrowRight size={20} />
            </button>
            <button onClick={() => navigate('/login')} className="btn btn-ghost btn-xl" style={{ borderRadius:14 }}>
              <Play size={16} />
              See live demo
            </button>
          </div>

          {/* Trust pills */}
          <div style={{ display:'flex', gap:24, justifyContent:'center', flexWrap:'wrap' }}>
            {[
              { icon: CheckCircle, text: 'No silent rejections', color: '#10b981' },
              { icon: Shield, text: 'SHA-256 audit trail', color: '#3b82f6' },
              { icon: Zap, text: 'OCR for scanned docs', color: '#8b5cf6' },
              { icon: Globe, text: 'Multi-department', color: '#06b6d4' },
            ].map(({ icon: Icon, text, color }) => (
              <div key={text} style={{ display:'flex', alignItems:'center', gap:7, fontSize:13, color:'var(--text-muted)', fontWeight:500 }}>
                <Icon size={14} color={color} />
                {text}
              </div>
            ))}
          </div>
        </div>

        {/* Mock UI */}
        <div style={{ maxWidth:1140, margin:"72px auto 0", padding:"0 28px", animationDelay:"0.1s" }} className="fade-up">
          <HeroDashboard />
        </div>
      </section>

      {/* ── Stats ── */}
      <div ref={statsRef}>
        <section style={{ borderTop:'1px solid var(--border-faint)', borderBottom:'1px solid var(--border-faint)', padding:'60px 28px' }}>
          <div style={{ maxWidth:1000, margin:'0 auto', display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:40, textAlign:'center' }}>
            {STATS.map((s, i) => (
              <div key={s.label} className="stagger fade-in">
                <div style={{ display:'flex', alignItems:'center', justifyContent:'center', gap:8, marginBottom:10 }}>
                  <div style={{ width:36, height:36, borderRadius:10, background:'rgba(59,130,246,0.08)', border:'1px solid rgba(59,130,246,0.15)', display:'flex', alignItems:'center', justifyContent:'center' }}>
                    <s.icon size={16} color="#60a5fa" />
                  </div>
                </div>
                <div className="text-gradient" style={{ fontFamily:'Syne, sans-serif', fontSize:'clamp(32px,4vw,48px)', fontWeight:800, letterSpacing:'-0.04em', lineHeight:1 }}>
                  {counts[i]}{s.suffix}
                </div>
                <div style={{ fontSize:12.5, color:'var(--text-muted)', marginTop:8, fontWeight:500 }}>{s.label}</div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* ── Features ── */}
      <section id="features" style={{ padding:'100px 28px' }}>
        <div style={{ maxWidth:1160, margin:'0 auto' }}>
          <div style={{ marginBottom:56 }}>
            <div className="section-label" style={{ marginBottom:16 }}>Features</div>
            <h2 style={{ fontFamily:'Syne, sans-serif', fontSize:'clamp(28px,4vw,46px)', fontWeight:800, letterSpacing:'-0.03em', color:'var(--text-primary)', lineHeight:1.12 }}>
              Everything procurement<br />teams need
            </h2>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(280px,1fr))', gap:18 }} className="stagger">
            {FEATURES.map(f => <FeatureCard key={f.title} {...f} />)}
          </div>
        </div>
      </section>

      {/* ── How it works ── */}
      <section id="how" style={{ padding:'100px 28px', background:'linear-gradient(180deg, transparent, rgba(59,130,246,0.025) 50%, transparent)' }}>
        <div style={{ maxWidth:1080, margin:'0 auto' }}>
          <div style={{ marginBottom:56 }}>
            <div className="section-label" style={{ marginBottom:16 }}>Process</div>
            <h2 style={{ fontFamily:'Syne, sans-serif', fontSize:'clamp(28px,4vw,46px)', fontWeight:800, letterSpacing:'-0.03em', color:'var(--text-primary)', lineHeight:1.12 }}>
              From upload to signed<br />report in 4 steps
            </h2>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(220px,1fr))', gap:8 }}>
            {HOW.map((h, i) => (
              <div key={h.n} style={{ padding:'32px 28px', borderRadius:16, background:'var(--bg-card)', border:'1px solid var(--border-faint)', position:'relative', transition:'border-color 0.2s,transform 0.2s' }}
                className="glass-hover">
                {/* Connector line */}
                {i < HOW.length-1 && (
                  <div style={{ position:'absolute', top:44, right:-5, width:10, height:1, background:'linear-gradient(90deg,var(--border-default),transparent)' }} />
                )}
                <div style={{ fontFamily:'JetBrains Mono, monospace', fontSize:11, color:h.color, letterSpacing:'0.1em', fontWeight:600, marginBottom:20 }}>
                  STEP {h.n}
                </div>
                <div style={{ width:40, height:40, borderRadius:10, background:`${h.color}14`, border:`1px solid ${h.color}28`, display:'flex', alignItems:'center', justifyContent:'center', marginBottom:18 }}>
                  <div style={{ width:10, height:10, borderRadius:'50%', background:h.color }} />
                </div>
                <h3 style={{ fontFamily:'Syne, sans-serif', fontSize:18, fontWeight:700, color:'var(--text-primary)', marginBottom:12, letterSpacing:'-0.02em' }}>{h.title}</h3>
                <p style={{ fontSize:13.5, color:'var(--text-secondary)', lineHeight:1.65 }}>{h.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Testimonials ── */}
      <section id="testimonials" style={{ padding:'100px 28px' }}>
        <div style={{ maxWidth:860, margin:'0 auto', textAlign:'center' }}>
          <div className="section-label" style={{ marginBottom:16 }}>Testimonials</div>
          <h2 style={{ fontFamily:'Syne, sans-serif', fontSize:'clamp(28px,4vw,44px)', fontWeight:800, letterSpacing:'-0.03em', color:'var(--text-primary)', marginBottom:52 }}>
            Trusted by procurement teams
          </h2>

          <div style={{ position:'relative', overflow:'hidden' }}>
            {TESTIMONIALS.map((t, i) => (
              <div key={i} style={{ transition:'all 0.5s cubic-bezier(0.16,1,0.3,1)', opacity:i===activeTestimonial?1:0, position:i===activeTestimonial?'relative':'absolute', top:0, left:0, right:0, pointerEvents:i===activeTestimonial?'auto':'none' }}>
                <div className="glass" style={{ padding:'40px 48px', textAlign:'left' }}>
                  <div style={{ display:'flex', gap:4, marginBottom:20 }}>
                    {[...Array(t.rating)].map((_,j) => <Star key={j} size={16} color="#f59e0b" fill="#f59e0b" />)}
                  </div>
                  <p style={{ fontSize:'clamp(16px,2vw,20px)', color:'var(--text-primary)', lineHeight:1.65, fontStyle:'italic', marginBottom:28 }}>
                    "{t.text}"
                  </p>
                  <div style={{ display:'flex', alignItems:'center', gap:14 }}>
                    <div style={{ width:44, height:44, borderRadius:'50%', background:'linear-gradient(135deg,#3b82f6,#8b5cf6)', display:'flex', alignItems:'center', justifyContent:'center', fontFamily:'Syne, sans-serif', fontWeight:800, fontSize:16, color:'#fff' }}>
                      {t.name[0]}
                    </div>
                    <div>
                      <div style={{ fontWeight:700, fontSize:14, color:'var(--text-primary)' }}>{t.name}</div>
                      <div style={{ fontSize:12, color:'var(--text-muted)' }}>{t.role}</div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Dots */}
          <div style={{ display:'flex', gap:8, justifyContent:'center', marginTop:24 }}>
            {TESTIMONIALS.map((_,i) => (
              <button key={i} onClick={() => setActiveTestimonial(i)}
                style={{ width:i===activeTestimonial?24:8, height:8, borderRadius:999, border:'none', cursor:'pointer', background:i===activeTestimonial?'#3b82f6':'var(--border-default)', transition:'all 0.3s' }} />
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA Banner ── */}
      <section style={{ padding:'60px 28px 100px' }}>
        <div style={{ maxWidth:900, margin:'0 auto', padding:'72px 60px', borderRadius:24, background:'linear-gradient(135deg, rgba(59,130,246,0.07), rgba(139,92,246,0.07))', border:'1px solid rgba(59,130,246,0.15)', position:'relative', overflow:'hidden', textAlign:'center' }}>
          <div style={{ position:'absolute', inset:0, background:'radial-gradient(ellipse at 50% -10%, rgba(59,130,246,0.12), transparent 60%)', pointerEvents:'none' }} />
          <div style={{ position:'absolute', top:-40, right:-40, width:200, height:200, background:'radial-gradient(circle, rgba(139,92,246,0.12), transparent 70%)', borderRadius:'50%', pointerEvents:'none' }} />
          <div style={{ position:'relative' }}>
            <div className="section-label" style={{ marginBottom:20 }}>Get started today</div>
            <h2 style={{ fontFamily:'Syne, sans-serif', fontSize:'clamp(28px,4vw,50px)', fontWeight:800, letterSpacing:'-0.03em', color:'var(--text-primary)', marginBottom:18, lineHeight:1.1 }}>
              Ready to modernize<br />your tender process?
            </h2>
            <p style={{ fontSize:17, color:'var(--text-secondary)', marginBottom:40, lineHeight:1.6, maxWidth:500, margin:'0 auto 40px' }}>
              Free to start. No credit card. No templates. Just upload and evaluate.
            </p>
            <div style={{ display:'flex', gap:14, justifyContent:'center', flexWrap:'wrap' }}>
              <button onClick={() => navigate('/register')} className="btn btn-primary btn-xl" style={{ borderRadius:14 }}>
                Create free account <ArrowRight size={18} />
              </button>
              <button onClick={() => navigate('/login')} className="btn btn-ghost btn-xl" style={{ borderRadius:14 }}>
                Sign in to dashboard
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* ── Footer ── */}
      <footer style={{ borderTop:'1px solid var(--border-faint)', padding:'40px 28px' }}>
        <div style={{ maxWidth:1160, margin:'0 auto', display:'flex', alignItems:'center', justifyContent:'space-between', flexWrap:'wrap', gap:20 }}>
          <Logo />
          <div style={{ display:'flex', gap:28, flexWrap:'wrap' }}>
            {['Privacy', 'Terms', 'Contact', 'Documentation'].map(l => (
              <a key={l} href="#" style={{ fontSize:13, color:'var(--text-muted)', transition:'color 0.15s' }}
                onMouseEnter={e => e.target.style.color='var(--text-secondary)'}
                onMouseLeave={e => e.target.style.color='var(--text-muted)'}>
                {l}
              </a>
            ))}
          </div>
          <p style={{ fontSize:12, color:'var(--text-dim)' }}>© 2025 TenderSense AI · Government procurement transparency</p>
        </div>
      </footer>
    </div>
  )
}

/* ── Sub-components ── */
export function Logo({ small } = {}) {
  return (
    <div style={{ display:'flex', alignItems:'center', gap:10 }}>
      <div style={{ width:small?26:32, height:small?26:32, background:'linear-gradient(135deg,#3b82f6,#8b5cf6)', borderRadius:small?7:9, display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0, boxShadow:'0 4px 12px rgba(59,130,246,0.3)' }}>
        <Shield size={small?13:17} color="white" />
      </div>
      <span style={{ fontFamily:'Syne, sans-serif', fontWeight:800, fontSize:small?14:19, letterSpacing:'-0.03em', color:'var(--text-primary)' }}>
        TenderSense<span style={{ color:'#3b82f6' }}>AI</span>
      </span>
    </div>
  )
}

function FeatureCard({ icon: Icon, title, desc, color, tag }) {
  return (
    <div className="glass glass-hover fade-in" style={{ padding:'28px 26px' }}>
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:20 }}>
        <div style={{ width:44, height:44, borderRadius:11, background:`${color}14`, border:`1px solid ${color}22`, display:'flex', alignItems:'center', justifyContent:'center' }}>
          <Icon size={20} color={color} />
        </div>
        <span style={{ fontSize:10, padding:'3px 9px', borderRadius:999, background:`${color}12`, color, border:`1px solid ${color}22`, fontWeight:700, letterSpacing:'0.05em' }}>
          {tag}
        </span>
      </div>
      <h3 style={{ fontFamily:'Syne, sans-serif', fontSize:16, fontWeight:700, color:'var(--text-primary)', marginBottom:10, letterSpacing:'-0.02em' }}>{title}</h3>
      <p style={{ fontSize:13.5, color:'var(--text-secondary)', lineHeight:1.65 }}>{desc}</p>
    </div>
  )
}

function HeroDashboard() {
  const rows = [
    { name:'M/s Apex Solutions Ltd', status:'eligible', scores:['pass','pass','pass','pass','pass'] },
    { name:'Global Infra Corp', status:'not_eligible', scores:['pass','fail','pass','pass','pass'] },
    { name:'Bharat Security Systems', status:'manual_review', scores:['pass','pass','review','pass','pass'] },
    { name:'Shield Force Pvt Ltd', status:'eligible', scores:['pass','pass','pass','pass','pass'] },
  ]
  const sc = { pass:'#10b981', fail:'#ef4444', review:'#f59e0b' }
  const oc = { eligible:'#10b981', not_eligible:'#ef4444', manual_review:'#f59e0b' }
  const criteria = ['Min Turnover', 'ISO Cert', 'GST Reg', 'Experience', 'EMD']

  return (
    <div style={{ borderRadius:18, border:'1px solid var(--border-subtle)', background:'var(--bg-surface)', overflow:'hidden', boxShadow:'0 48px 100px rgba(0,0,0,0.6)' }}>
      {/* Chrome */}
      <div style={{ height:44, background:'var(--bg-raised)', borderBottom:'1px solid var(--border-faint)', display:'flex', alignItems:'center', paddingLeft:18, gap:8 }}>
        {['#ef4444','#f59e0b','#10b981'].map((c,i) => <div key={i} style={{ width:12,height:12,borderRadius:'50%',background:c,opacity:0.8 }} />)}
        <span style={{ marginLeft:14, fontSize:12, color:'var(--text-muted)', fontFamily:'JetBrains Mono, monospace' }}>tendersense.ai / evaluation / CRPF-2025-001</span>
        <div style={{ marginLeft:'auto', marginRight:18, display:'flex', gap:6 }}>
          <span className="badge badge-green" style={{ fontSize:10 }}>● Live</span>
        </div>
      </div>
      {/* Stats row */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(5,1fr)', borderBottom:'1px solid var(--border-faint)' }}>
        {[['Total','4','var(--text-primary)'],['Eligible','2','#10b981'],['Not Eligible','1','#ef4444'],['Review','1','#f59e0b'],['Criteria','5','#60a5fa']].map(([l,v,c]) => (
          <div key={l} style={{ padding:'16px 20px', borderRight:'1px solid var(--border-faint)' }}>
            <div style={{ fontSize:10, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase', marginBottom:6 }}>{l}</div>
            <div style={{ fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, color:c, letterSpacing:'-0.04em' }}>{v}</div>
          </div>
        ))}
      </div>
      {/* Table header */}
      <div style={{ display:'grid', gridTemplateColumns:'200px repeat(5,1fr) 120px', padding:'10px 20px', background:'rgba(255,255,255,0.015)', borderBottom:'1px solid var(--border-faint)' }}>
        {['Bidder',...criteria,'Verdict'].map(h => (
          <div key={h} style={{ fontSize:10, color:'var(--text-muted)', fontWeight:700, letterSpacing:'0.07em', textTransform:'uppercase' }}>{h}</div>
        ))}
      </div>
      {/* Table rows */}
      {rows.map((r,i) => (
        <div key={i} style={{ display:'grid', gridTemplateColumns:'200px repeat(5,1fr) 120px', padding:'13px 20px', borderBottom:i<rows.length-1?'1px solid var(--border-faint)':'none', alignItems:'center', transition:'background 0.15s' }}
          onMouseEnter={e=>e.currentTarget.style.background='rgba(255,255,255,0.018)'}
          onMouseLeave={e=>e.currentTarget.style.background='transparent'}>
          <div style={{ fontSize:13, fontWeight:500, color:'var(--text-secondary)' }}>{r.name}</div>
          {r.scores.map((s,j) => (
            <div key={j}>
              <span style={{ fontSize:10, padding:'3px 9px', borderRadius:999, background:`${sc[s]}14`, color:sc[s], border:`1px solid ${sc[s]}25`, fontWeight:700, letterSpacing:'0.04em' }}>
                {s==='review'?'Review':s.toUpperCase()}
              </span>
            </div>
          ))}
          <div>
            <span style={{ fontSize:11, padding:'4px 12px', borderRadius:999, background:`${oc[r.status]}12`, color:oc[r.status], border:`1px solid ${oc[r.status]}28`, fontWeight:700, letterSpacing:'0.03em' }}>
              {r.status.replace('_',' ')}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}
