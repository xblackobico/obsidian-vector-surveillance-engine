import { Activity, BarChart3, BellRing, BriefcaseBusiness, ChevronLeft, ChevronRight, Globe2, LayoutDashboard, PieChart, Search } from 'lucide-react'

const items = [
  ['overview', 'Overview', LayoutDashboard],
  ['screener', 'Watchlist', Search],
  ['deepdive', 'Stock Analysis', BarChart3],
  ['sectors', 'Sector Intelligence', Globe2],
  ['portfolio', 'Portfolio', PieChart],
  ['alerts', 'Alerts Center', BellRing],
  ['research', 'Research Workspace', BriefcaseBusiness],
  ['history', 'History', Activity],
]

export default function Sidebar({ collapsed, setCollapsed, currentPage, onNavigate }) {
  return (
    <aside className={`relative border-r border-white/10 bg-[#040911] transition-all duration-300 ${collapsed ? 'w-[88px]' : 'w-[280px]'}`}>
      <button
        aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        className="absolute -right-4 top-6 z-20 flex h-9 w-9 items-center justify-center rounded-full border border-cyan-400/20 bg-[#0c1624] text-cyan-200 shadow-[0_0_20px_rgba(0,0,0,0.35)] hover:bg-[#102033]"
        onClick={() => setCollapsed(!collapsed)}
      >
        {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
      </button>
      <div className="flex h-full flex-col px-4 py-6">
        <nav className="space-y-2">
          {items.map(([key, label, Icon]) => {
            const active = currentPage === key
            return (
              <button
                key={key}
                onClick={() => onNavigate(key)}
                className={`group flex w-full cursor-pointer items-center gap-3 rounded-2xl px-4 py-3 text-left transition-all duration-200 ${
                  active
                    ? 'border border-cyan-400/20 bg-[linear-gradient(90deg,rgba(11,31,49,0.95),rgba(16,44,70,0.92))] text-white shadow-[0_0_0_1px_rgba(34,211,238,0.08)]'
                    : 'border border-transparent text-slate-300 hover:border-white/10 hover:bg-white/5 hover:text-white'
                }`}
              >
                <Icon size={18} className={active ? 'text-cyan-300' : 'text-slate-400 group-hover:text-cyan-200'} />
                {!collapsed && <span className="font-medium">{label}</span>}
              </button>
            )
          })}
        </nav>

        {!collapsed && (
          <div className="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-400">
            <div className="flex items-center gap-3">
              <img src="/shield-logo.png" alt="Shield" className="h-10 w-10 object-contain opacity-95" />
              <div>
                <div className="font-semibold text-slate-200">Surveillance Engine v1.0.1</div>
                <div className="text-xs text-slate-500">Institutional market intelligence workspace</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </aside>
  )
}
