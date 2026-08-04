import { CheckCircle, XCircle, Info, X } from 'lucide-react'

const ICONS = {
  success: <CheckCircle size={16} color="#34d399" />,
  error:   <XCircle    size={16} color="#f87171" />,
  info:    <Info       size={16} color="#60a5fa" />,
}

export default function ToastContainer({ toasts, remove }) {
  return (
    <div style={{ position:'fixed', bottom:24, right:24, zIndex:9999, display:'flex', flexDirection:'column', gap:10 }}>
      {toasts.map(t => (
        <div key={t.id} className={`toast ${t.type}`}>
          {ICONS[t.type] || ICONS.info}
          <span style={{ flex:1, fontSize:13, lineHeight:1.4 }}>{t.msg}</span>
          {remove && (
            <button onClick={() => remove(t.id)} style={{ background:'none', border:'none', cursor:'pointer', color:'var(--text-muted)', padding:2 }}>
              <X size={13} />
            </button>
          )}
        </div>
      ))}
    </div>
  )
}
