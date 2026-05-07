import { create } from 'zustand'

const useTenderStore = create((set, get) => ({
  // Tender
  tender: null,
  setTender: (tender) => set({ tender }),

  // Bidders  [ { id, name, status: 'uploading'|'done'|'error' } ]
  bidders: [],
  addBidder: (bidder) => set((s) => ({ bidders: [...s.bidders, bidder] })),
  updateBidder: (id, patch) =>
    set((s) => ({
      bidders: s.bidders.map((b) => (b.id === id ? { ...b, ...patch } : b)),
    })),
  clearBidders: () => set({ bidders: [] }),

  // Report
  report: null,
  setReport: (report) => set({ report }),

  // UI
  activeStep: 'upload',   // 'upload' | 'criteria' | 'evaluate' | 'report'
  setStep: (step) => set({ activeStep: step }),

  // Reset everything
  reset: () => set({ tender: null, bidders: [], report: null, activeStep: 'upload' }),
}))

export default useTenderStore
