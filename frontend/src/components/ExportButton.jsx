import { downloadReportJson, downloadReportCsv } from '../api/client'

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export default function ExportButton({ reportId }) {
  const handleJson = async () => {
    const res = await downloadReportJson(reportId)
    triggerDownload(res.data, `tendersense_report_${reportId}.json`)
  }
  const handleCsv = async () => {
    const res = await downloadReportCsv(reportId)
    triggerDownload(res.data, `tendersense_evaluation_${reportId}.csv`)
  }

  return (
    <div style={{ display: 'flex', gap: 8 }}>
      <button onClick={handleCsv} style={btnStyle('#34d399', 'rgba(16,185,129,0.1)', 'rgba(16,185,129,0.25)')}>
        ↓ CSV
      </button>
      <button onClick={handleJson} style={btnStyle('#60a5fa', 'rgba(59,130,246,0.1)', 'rgba(59,130,246,0.25)')}>
        ↓ JSON
      </button>
    </div>
  )
}

const btnStyle = (color, bg, border) => ({
  padding: '7px 16px', borderRadius: 7,
  border: `1px solid ${border}`,
  background: bg, color, fontSize: 12,
  cursor: 'pointer', fontFamily: 'inherit',
  letterSpacing: '0.04em', fontWeight: 600,
})
