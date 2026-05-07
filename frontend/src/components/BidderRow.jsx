import { useState } from 'react'
import VerdictBadge from './VerdictBadge'

export default function BidderRow({ evaluation, criteriaLabels }) {
  const [open, setOpen] = useState(false)

  return (
    <>
      <div
        onClick={() => setOpen((o) => !o)}
        style={{
          display: 'grid',
          gridTemplateColumns: `2fr repeat(${criteriaLabels.length}, 1fr) 110px`,
          padding: '13px 18px', cursor: 'pointer',
          borderBottom: '1px solid rgba(255,255,255,0.05)',
          background: open ? 'rgba(255,255,255,0.03)' : 'transparent',
          transition: 'background 0.15s',
        }}
      >
        <div style={{ fontSize: 13, color: '#cbd5e1', fontWeight: 500, display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ color: open ? '#60a5fa' : '#475569', fontSize: 10 }}>{open ? '▼' : '▶'}</span>
          {evaluation.bidder_name}
        </div>
        {evaluation.criteria_verdicts.map((v) => (
          <div key={v.criterion_id} style={{ display: 'flex', alignItems: 'center' }}>
            <VerdictBadge status={v.status} />
          </div>
        ))}
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <VerdictBadge status={evaluation.overall_status} />
        </div>
      </div>

      {open && (
        <div style={{ padding: '12px 18px 16px', borderBottom: '1px solid rgba(255,255,255,0.05)', background: 'rgba(10,13,18,0.6)' }}>
          <div style={{ marginBottom: 10, fontSize: 12, color: '#64748b' }}>
            <strong style={{ color: '#94a3b8' }}>Overall: </strong>{evaluation.overall_reason}
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {evaluation.criteria_verdicts.map((v) => (
              <div key={v.criterion_id} style={{
                display: 'grid', gridTemplateColumns: '160px 180px 160px 1fr',
                gap: 12, padding: '10px 14px', borderRadius: 8,
                border: `1px solid ${
                  v.status === 'pass' ? 'rgba(16,185,129,0.15)'
                  : v.status === 'fail' ? 'rgba(239,68,68,0.15)'
                  : 'rgba(251,191,36,0.15)'
                }`,
                background: v.status === 'pass' ? 'rgba(16,185,129,0.04)'
                  : v.status === 'fail' ? 'rgba(239,68,68,0.04)'
                  : 'rgba(251,191,36,0.04)',
              }}>
                <div>
                  <div style={{ fontSize: 9, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 3 }}>Criterion</div>
                  <div style={{ fontSize: 12, color: '#94a3b8' }}>{v.criterion_label}</div>
                </div>
                <div>
                  <div style={{ fontSize: 9, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 3 }}>Source Document</div>
                  <div style={{ fontSize: 12, color: '#94a3b8' }}>{v.source_document}</div>
                </div>
                <div>
                  <div style={{ fontSize: 9, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 3 }}>Extracted Value</div>
                  <div style={{ fontSize: 12, color: '#e2e8f0', fontWeight: 500 }}>{v.extracted_value || '—'}</div>
                </div>
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8 }}>
                  <div>
                    <div style={{ fontSize: 9, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 3 }}>Reason</div>
                    <div style={{ fontSize: 11, color: '#64748b', lineHeight: 1.5 }}>{v.reason}</div>
                    {v.review_reason && (
                      <div style={{ marginTop: 4, fontSize: 10, color: '#fbbf24' }}>⚠ {v.review_reason}</div>
                    )}
                  </div>
                  <VerdictBadge status={v.status} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  )
}
