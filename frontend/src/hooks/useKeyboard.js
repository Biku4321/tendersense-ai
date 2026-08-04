import { useEffect } from 'react'
export function useKeyboard(key, handler, deps = []) {
  useEffect(() => {
    const fn = (e) => { if (e.key === key) handler(e) }
    window.addEventListener('keydown', fn)
    return () => window.removeEventListener('keydown', fn)
  }, deps)
}
