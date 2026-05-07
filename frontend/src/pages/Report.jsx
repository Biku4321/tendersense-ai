import { useNavigate } from 'react-router-dom'
import useTenderStore from '../store/useTenderStore'
import AuditTrail from '../components/AuditTrail'
import ExportButton from '../components/ExportButton'

export default function Report() {
  const navigate = useNavigate()
  const { report, tender } = useTenderStore()

  if (!report) return (
    <div style={{ color: '#64748b', fontSize: 13 }}>
      No report yet. <span style={{ color: '#60a5fa', cursor: 'pointer' }} onClick={() => navigate('/')}>Start evaluation →</span>
    </div>
  )

  // Compute hash display (first 16 chars of last audit entry hash or placeholder)
  const lastEntry = report.audit_log?.[report.audit_log.length - 1]
  const hashHint = lastEntry?.details?.audit_hash?.slice(0, 16) || 'pending'

  return (
    <div className="fade-in">
      <div style={{ marginBottom: 28, display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 style={h1}>Audit Trail</h1>
          <p style={sub}>
            Complete log for <strong style={{ color: '#94a3b8' }}>{tender?.title || tender?.filename}</strong>
            {' '}· {report.audit_log?.length || 0} entries · SHA-256: <code style={{ color: '#64748b', fontSize: 10 }}>{hashHint}…</code>
          </p>
        </div>
        <ExportButton reportId={report.id} />
      </div>

      <AuditTrail entries={report.audit_log || []} />

      <div style={{ marginTop: 14, fontSize: 12, color: '#475569' }}>
        This log is append-only and SHA-256 signed. Suitable for formal government procurement sign-off.
      </div>
    </div>
  )
}

const h1 = { fontFamily: 'Syne, sans-serif', fontSize: 28, fontWeight: 800, letterSpacing: '-0.03em', marginBottom: 6, color: '#f1f5f9' }
const sub = { color: '#64748b', fontSize: 13, lineHeight: 1.6 }
