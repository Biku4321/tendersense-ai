const TYPE_COLORS = {
  financial:    '#60a5fa',
  technical:    '#f472b6',
  experience:   '#a78bfa',
  compliance:   '#34d399',
  certification:'#fb923c',
  other:        '#94a3b8',
}

export default function CriterionCard({ criterion, index }) {
  const color = TYPE_COLORS[criterion.type] || '#94a3b8'
  return (
    <div style={{
      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '14px 18px', borderRadius: 10,
      border: '1px solid rgba(255,255,255,0.07)',
      background: 'rgba(255,255,255,0.02)',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        <span style={{ fontSize: 11, color: '#475569', minWidth: 20 }}>C{index + 1}</span>
        <span style={{
          fontSize: 10, padding: '2px 8px', borderRadius: 4,
          background: `${color}18`, color, border: `1px solid ${color}30`,
          textTransform: 'uppercase', letterSpacing: '0.06em', fontWeight: 600,
        }}>{criterion.type}</span>
        <div>
          <div style={{ fontSize: 13, color: '#e2e8f0', fontWeight: 500 }}>{criterion.label}</div>
          <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>
            Required: {criterion.threshold || '—'} {criterion.unit ? `(${criterion.unit})` : ''}
          </div>
        </div>
      </div>
      <span style={{
        fontSize: 10, padding: '2px 9px', borderRadius: 4, letterSpacing: '0.06em', fontWeight: 600,
        ...(criterion.mandatory
          ? { background: 'rgba(239,68,68,0.1)', color: '#f87171', border: '1px solid rgba(239,68,68,0.2)' }
          : { background: 'rgba(255,255,255,0.04)', color: '#64748b', border: '1px solid rgba(255,255,255,0.08)' }),
      }}>
        {criterion.mandatory ? 'MANDATORY' : 'OPTIONAL'}
      </span>
    </div>
  )
}
