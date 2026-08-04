export default function EmptyState({ icon: Icon, title, desc, action }) {
  return (
    <div style={{ textAlign:'center', padding:'48px 24px' }}>
      {Icon && (
        <div style={{ width:52, height:52, borderRadius:14, background:'var(--bg-raised)', border:'1px solid var(--border-subtle)', display:'flex', alignItems:'center', justifyContent:'center', margin:'0 auto 18px' }}>
          <Icon size={22} color="var(--text-muted)" />
        </div>
      )}
      <div style={{ fontFamily:'Syne, sans-serif', fontSize:17, fontWeight:700, color:'var(--text-primary)', marginBottom:8 }}>{title}</div>
      {desc && <div style={{ fontSize:13, color:'var(--text-muted)', lineHeight:1.6, maxWidth:320, margin:'0 auto 20px' }}>{desc}</div>}
      {action}
    </div>
  )
}
