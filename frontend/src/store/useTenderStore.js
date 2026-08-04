import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      login: (user, accessToken, refreshToken) => set({ user, accessToken, refreshToken }),
      logout: () => set({ user: null, accessToken: null, refreshToken: null }),
      isAuthenticated: () => !!get().accessToken,
      canEvaluate: () => ['admin', 'evaluator'].includes(get().user?.role),
    }),
    {
      name: 'ts-auth',
      partialize: s => ({ user: s.user, accessToken: s.accessToken, refreshToken: s.refreshToken }),
    }
  )
)

const useTenderStore = create((set) => ({
  tender:  null,
  setTender: t => set({ tender: t }),
  bidders: [],
  addBidder: b => set(s => ({ bidders: [...s.bidders, b] })),
  updateBidder: (id, patch) => set(s => ({ bidders: s.bidders.map(b => b.id===id ? {...b,...patch} : b) })),
  clearBidders: () => set({ bidders: [] }),
  report: null,
  setReport: r => set({ report: r }),
  activeStep: 'upload',
  setStep: s => set({ activeStep: s }),
  reset: () => set({ tender: null, bidders: [], report: null, activeStep: 'upload' }),
}))

export default useTenderStore
