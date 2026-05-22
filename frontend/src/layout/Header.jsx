const PAGE_TITLES = {
  overview: 'Overview',
  screener: 'Watchlist',
  deepdive: 'Stock Analysis',
  sectors: 'Sector Intelligence',
  portfolio: 'Portfolio Intelligence',
  alerts: 'Alerts Center',
  research: 'Research Workspace',
  history: 'History',
}

export default function Header({ page = 'overview' }) {
  return (
    <header className="sticky top-0 z-30 border-b border-white/10 bg-black text-white shadow-[0_12px_24px_rgba(0,0,0,0.35)]">
      <div className="mx-auto grid max-w-[1920px] grid-cols-[auto_1fr] items-center gap-4 px-5 py-4 xl:px-8">
        <div className="flex items-center gap-4 xl:gap-5">
          <img
            src="/shield-logo.png"
            alt="Obsidian Vector"
            className="h-[72px] w-[72px] object-contain drop-shadow-[0_0_30px_rgba(59,130,246,0.3)] xl:h-[88px] xl:w-[88px]"
          />
          <div className="leading-none">
            <div className="text-[2.1rem] font-extrabold tracking-[0.08em] text-white xl:text-[2.5rem]">OBSIDIAN VECTOR</div>
            <div className="mt-2 text-[0.76rem] uppercase tracking-[0.46em] text-slate-300 xl:text-[0.86rem]">Surveillance Engine</div>
          </div>
        </div>
        <div className="flex justify-end">
          <div className="w-full max-w-[320px] rounded-2xl border border-white/10 bg-[#06090f] px-4 py-2.5 text-left shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]">
            <div className="text-[0.66rem] uppercase tracking-[0.34em] text-slate-500">Active Workspace</div>
            <div className="mt-1 text-[1.45rem] font-bold text-white xl:text-[1.65rem]">{PAGE_TITLES[page] || 'Overview'}</div>
          </div>
        </div>
      </div>
    </header>
  )
}
