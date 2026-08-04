import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line, AreaChart, Area } from 'recharts'
import { FileText, Users, BarChart3, Clock, ArrowRight, TrendingUp, Plus, Activity, CheckCircle, XCircle, AlertTriangle, RefreshCw, ExternalLink } from 'lucide-react'
import { getDashboardStats } from '../api/client'
import { useAuthStore } from '../store/useTenderStore'

const GREETINGS = { 0:'Good night', 5:'Good morning', 12:'Good afternoon', 17:'Good evening', 21:'Good night' }
function greeting() {
  const h = new Date().getHours()
  return Object.entries(GREETINGS).reverse().find(([k]) => h >= +k)?.[1] || 'Hello'
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background:'var(--bg-overlay)', border:'1px solid var(--border-default)', borderRadius:8, padding:'10px 14px', fontSize:12 }}>
      <div style={{ color:'var(--text-muted)', marginBottom:6 }}>{label}</div>
      {payload.map(p => (
        <div key={p.name} style={{ color:p.color, fontWeight:600 }}>{p.name}: {p.value}</div>
      ))}
    </div>
  )
}

export default function Dashboard() {
  const navigate = useNavigate()
  const user = useAuthStore(s => s.user)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  const load = async (silent = false) => {
    if (!silent) setLoading(true)
    else setRefreshing(true)
    try {
      const { data } = await getDashboardStats()
      setStats(data)
    } catch {}
    finally { setLoading(false); setRefreshing(false) }
  }

  useEffect(() => { load() }, [])

  if (loading) return <PageSkeleton />

  const o = stats?.overview || {}
  const e = stats?.eligibility || {}
  const recent = stats?.recent_evaluations || []
  const trend = stats?.monthly_trend || []

  const pieData = [
    { name:'Eligible',     value:e.eligible      || 0, color:'#10b981' },
    { name:'Not Eligible', value:e.not_eligible  || 0, color:'#ef4444' },
    { name:'Review',       value:e.manual_review || 0, color:'#f59e0b' },
  ].filter(d => d.value > 0)

  return (
    <div className="fade-up">
      {/* Header */}
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:28, gap:16, flexWrap:'wrap' }}>
        <div>
          <p style={{ fontSize:13, color:'var(--text-muted)', marginBottom:4 }}>
            {greeting()}, <span style={{ color:'var(--text-secondary)', fontWeight:500 }}>{user?.full_name?.split(' ')[0] || 'there'}</span>
          </p>
          <h1 style={{ fontFamily:'Syne, sans-serif', fontSize:28, fontWeight:800, letterSpacing:'-0.03em', color:'var(--text-primary)' }}>
            Procurement Dashboard
          </h1>
        </div>
        <div style={{ display:'flex', gap:10, alignItems:'center' }}>
          <button onClick={() => load(true)} className="btn btn-ghost btn-sm" style={{ gap:6 }}>
            <RefreshCw size={13} className={refreshing ? 'spin' : ''} />
            Refresh
          </button>
          <button onClick={() => navigate('/app')} className="btn btn-primary btn-sm">
            <Plus size={14} /> New Evaluation
          </button>
        </div>
      </div>

      {/* Stats grid */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(190px,1fr))', gap:14, marginBottom:24 }} className="stagger">
        <StatCard icon={FileText}  label="Total Tenders"   value={o.total_tenders ?? 0}       color="#3b82f6" delta="+2 this week" />
        <StatCard icon={BarChart3} label="Evaluations"     value={o.total_evaluations ?? 0}   color="#8b5cf6" delta={`${o.evaluations_this_month ?? 0} this month`} />
        <StatCard icon={Users}     label="Total Bidders"   value={o.total_bidders ?? 0}        color="#06b6d4" />
        <StatCard icon={CheckCircle} label="Eligible Rate" value={e.eligible_pct ? `${e.eligible_pct}%` : '—'} color="#10b981" />
      </div>

      {/* Charts row */}
      <div style={{ display:'grid', gridTemplateColumns:'1fr 320px', gap:16, marginBottom:16 }}>
        {/* Area chart */}
        <div className="glass" style={{ padding:24 }}>
          <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
            <div>
              <h3 style={{ fontSize:15, fontWeight:700, fontFamily:'Syne, sans-serif', color:'var(--text-primary)', marginBottom:3 }}>Evaluation Trend</h3>
              <p style={{ fontSize:12, color:'var(--text-muted)' }}>Last 6 months · eligible vs total bidders</p>
            </div>
            <TrendingUp size={16} color="var(--text-muted)" />
          </div>
          {trend.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={trend} margin={{ top:4, right:4, bottom:0, left:-20 }}>
                <defs>
                  <linearGradient id="colorElig" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#10b981" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorTotal" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.15} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="month" tick={{ fill:'var(--text-muted)', fontSize:11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill:'var(--text-muted)', fontSize:11 }} axisLine={false} tickLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="total_bidders"    name="Total"   stroke="#3b82f6" strokeWidth={2} fill="url(#colorTotal)" dot={false} />
                <Area type="monotone" dataKey="eligible_bidders" name="Eligible" stroke="#10b981" strokeWidth={2} fill="url(#colorElig)"  dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          ) : <EmptyState label="Run your first evaluation to see trends" />}
        </div>

        {/* Donut */}
        <div className="glass" style={{ padding:24 }}>
          <h3 style={{ fontSize:15, fontWeight:700, fontFamily:'Syne, sans-serif', color:'var(--text-primary)', marginBottom:4 }}>Eligibility Split</h3>
          <p style={{ fontSize:12, color:'var(--text-muted)', marginBottom:20 }}>All-time across {e.total_evaluated || 0} bidders</p>
          {pieData.length > 0 ? (
            <>
              <div style={{ display:'flex', justifyContent:'center', margin:'8px 0' }}>
                <div style={{ position:'relative' }}>
                  <PieChart width={150} height={150}>
                    <Pie data={pieData} cx={70} cy={70} innerRadius={44} outerRadius={68} paddingAngle={4} dataKey="value" strokeWidth={0}>
                      {pieData.map((e,i) => <Cell key={i} fill={e.color} />)}
                    </Pie>
                  </PieChart>
                  <div style={{ position:'absolute', top:'50%', left:'50%', transform:'translate(-50%,-50%)', textAlign:'center' }}>
                    <div style={{ fontFamily:'Syne, sans-serif', fontSize:22, fontWeight:800, color:'var(--text-primary)', lineHeight:1 }}>{e.eligible_pct || 0}%</div>
                    <div style={{ fontSize:9, color:'var(--text-muted)', fontWeight:600, letterSpacing:'0.06em', marginTop:2 }}>ELIGIBLE</div>
                  </div>
                </div>
              </div>
              <div style={{ display:'flex', flexDirection:'column', gap:8, marginTop:12 }}>
                {pieData.map(p => (
                  <div key={p.name} style={{ display:'flex', alignItems:'center', gap:10 }}>
                    <div style={{ width:8, height:8, borderRadius:'50%', background:p.color, flexShrink:0 }} />
                    <span style={{ fontSize:12.5, color:'var(--text-secondary)', flex:1 }}>{p.name}</span>
                    <span style={{ fontSize:13, fontWeight:700, color:p.color }}>{p.value}</span>
                  </div>
                ))}
              </div>
            </>
          ) : <EmptyState label="No evaluation data yet" />}
        </div>
      </div>

      {/* Recent evaluations */}
      <div className="glass" style={{ padding:24, marginBottom:16 }}>
        <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
          <div>
            <h3 style={{ fontSize:15, fontWeight:700, fontFamily:'Syne, sans-serif', color:'var(--text-primary)', marginBottom:3 }}>Recent Evaluations</h3>
            <p style={{ fontSize:12, color:'var(--text-muted)' }}>Latest 5 completed evaluations</p>
          </div>
        </div>
        {recent.length > 0 ? (
          <div>
            {/* Table header */}
            <div style={{ display:'grid', gridTemplateColumns:'1fr 90px 90px 90px 100px', gap:12, padding:'8px 12px', borderBottom:'1px solid var(--border-faint)', marginBottom:4 }}>
              {['Tender','Eligible','Not Eligible','Review','Date'].map(h => (
                <div key={h} style={{ fontSize:10, fontWeight:700, color:'var(--text-muted)', letterSpacing:'0.07em', textTransform:'uppercase' }}>{h}</div>
              ))}
            </div>
            {recent.map((r, i) => (
              <div key={r.id} style={{ display:'grid', gridTemplateColumns:'1fr 90px 90px 90px 100px', gap:12, padding:'11px 12px', borderRadius:8, cursor:'pointer', transition:'background 0.15s' }}
                onMouseEnter={e => e.currentTarget.style.background='rgba(255,255,255,0.025)'}
                onMouseLeave={e => e.currentTarget.style.background='transparent'}>
                <div style={{ fontSize:13, fontWeight:500, color:'var(--text-primary)', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{r.tender_title || 'Untitled'}</div>
                <div style={{ fontSize:13, color:'#10b981', fontWeight:600 }}>✓ {r.eligible}</div>
                <div style={{ fontSize:13, color:'#ef4444', fontWeight:600 }}>✗ {r.not_eligible}</div>
                <div style={{ fontSize:13, color:r.manual_review>0?'#f59e0b':'var(--text-muted)', fontWeight:600 }}>{r.manual_review>0?`⚠ ${r.manual_review}`:'—'}</div>
                <div style={{ fontSize:12, color:'var(--text-muted)' }}>{new Date(r.generated_at).toLocaleDateString('en-IN',{day:'numeric',month:'short'})}</div>
              </div>
            ))}
          </div>
        ) : (
          <div style={{ textAlign:'center', padding:'36px 0', color:'var(--text-muted)', fontSize:14 }}>
            No evaluations yet.{' '}
            <button onClick={() => navigate('/app')} style={{ background:'none', border:'none', color:'#60a5fa', cursor:'pointer', fontSize:14, fontWeight:500 }}>
              Start your first →
            </button>
          </div>
        )}
      </div>

      {/* Quick start banner */}
      {!recent.length && (
        <div style={{ padding:'28px 32px', borderRadius:14, background:'linear-gradient(135deg, rgba(59,130,246,0.07), rgba(139,92,246,0.06))', border:'1px solid rgba(59,130,246,0.14)', display:'flex', alignItems:'center', justifyContent:'space-between', gap:20, flexWrap:'wrap' }}>
          <div>
            <div style={{ fontFamily:'Syne, sans-serif', fontSize:17, fontWeight:800, letterSpacing:'-0.02em', color:'var(--text-primary)', marginBottom:6 }}>
              Start your first evaluation
            </div>
            <div style={{ fontSize:13, color:'var(--text-muted)', lineHeight:1.6 }}>
              Upload a tender document — AI extracts criteria, you add bidders, get verdicts in minutes.
            </div>
          </div>
          <button onClick={() => navigate('/app')} className="btn btn-primary" style={{ whiteSpace:'nowrap', gap:8 }}>
            Upload tender <ArrowRight size={15} />
          </button>
        </div>
      )}
    </div>
  )
}

function StatCard({ icon: Icon, label, value, color, delta }) {
  return (
    <div className="glass glass-hover" style={{ padding:'20px 22px' }}>
      <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:16 }}>
        <span style={{ fontSize:11.5, color:'var(--text-muted)', fontWeight:500 }}>{label}</span>
        <div style={{ width:34, height:34, borderRadius:9, background:`${color}14`, border:`1px solid ${color}22`, display:'flex', alignItems:'center', justifyContent:'center' }}>
          <Icon size={15} color={color} />
        </div>
      </div>
      <div style={{ fontFamily:'Syne, sans-serif', fontSize:34, fontWeight:800, letterSpacing:'-0.04em', color:'var(--text-primary)', lineHeight:1, marginBottom:delta?8:0 }}>
        {value}
      </div>
      {delta && <div style={{ fontSize:11, color:'var(--text-muted)' }}>{delta}</div>}
    </div>
  )
}

function EmptyState({ label }) {
  return <div style={{ height:160, display:'flex', alignItems:'center', justifyContent:'center', color:'var(--text-muted)', fontSize:13 }}>{label}</div>
}

function PageSkeleton() {
  return (
    <div>
      <div className="skeleton" style={{ width:220, height:32, marginBottom:8 }} />
      <div className="skeleton" style={{ width:160, height:16, marginBottom:32 }} />
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:14, marginBottom:24 }}>
        {[...Array(4)].map((_,i) => <div key={i} className="skeleton" style={{ height:100, borderRadius:14 }} />)}
      </div>
      <div style={{ display:'grid', gridTemplateColumns:'1fr 320px', gap:16 }}>
        <div className="skeleton" style={{ height:280, borderRadius:14 }} />
        <div className="skeleton" style={{ height:280, borderRadius:14 }} />
      </div>
    </div>
  )
}
