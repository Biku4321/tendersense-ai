export default function AuditTrail({ entries = [] }) {
  if (!entries.length) return <div style={{ color: '#475569', fontSize: 13 }}>No audit entries yet.</div>

  return (
    <div style={{ border: '1px solid rgba(255,255,255,0.07)', borderRadius: 10, overflow: 'hidden' }}>
      {entries.map((entry, i) => {
        const isAI = entry.actor === 'ai'
        return (
          <div key={i} style={{
            display: 'grid', gridTemplateColumns: '180px 70px 1fr',
            alignItems: 'flex-start', gap: 12,
            padding: '11px 18px',
            borderBottom: i < entries.length - 1 ? '1px solid rgba(255,255,255,0.04)' : 'none',
            background: i % 2 === 0 ? 'rgba(255,255,255,0.01)' : 'transparent',
          }}>
            <span style={{ fontSize: 10, color: '#475569', fontVariantNumeric: 'tabular-nums', paddingTop: 1 }}>
              {new Date(entry.timestamp).toLocaleTimeString()}
            </span>
            <span style={{
              fontSize: 10, padding: '2px 7px', borderRadius: 4, width: 'fit-content',
              background: isAI ? 'rgba(59,130,246,0.1)' : 'rgba(255,255,255,0.04)',
              border: `1px solid ${isAI ? 'rgba(59,130,246,0.2)' : 'rgba(255,255,255,0.08)'}`,
              color: isAI ? '#60a5fa' : '#64748b',
              letterSpacing: '0.05em', fontWeight: 600,
            }}>{entry.actor?.toUpperCase()}</span>
            <span style={{ fontSize: 12, color: '#94a3b8', lineHeight: 1.5 }}>{entry.action}</span>
          </div>
        )
      })}
    </div>
  )
}
