import { Star } from 'lucide-react'
import TickerLogo from './TickerLogo'
import { displaySignal, signalClassName } from '../utils/signalUtils'

export default function ScreenerTable({ title='Opportunity Screener', rows, selectedTicker, onSelect, watchlist = [], onToggleWatchlist, maxHeight = '760px' }) {
  return (
    <div className="panel overflow-hidden">
      <div className="border-b border-white/10 bg-black px-5 py-3 text-base font-bold text-white">{title}</div>
      <div className="overflow-auto" style={{ maxHeight }}>
        <table className="min-w-full text-sm">
          <thead className="sticky top-0 z-10 bg-[#08111b] text-slate-400">
            <tr>
              {['', 'Ticker', 'Company', 'Country', 'Sector', 'Price', 'Opp. Score', 'Signal'].map(h => <th key={h} className="px-4 py-3 text-left font-medium">{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const active = selectedTicker === row.ticker
              const starred = watchlist.includes(row.ticker)
              const signal = displaySignal(row)
              return (
                <tr
                  key={row.ticker}
                  onClick={() => onSelect?.(row.ticker)}
                  className={`cursor-pointer border-t border-white/5 transition ${active ? 'bg-cyan-500/12 shadow-[inset_2px_0_0_0_rgba(34,211,238,0.85)]' : 'hover:bg-white/5'}`}
                >
                  <td className="px-3 py-3">
                    <button
                      type="button"
                      title={starred ? 'Remove from watchlist' : 'Add to watchlist'}
                      onClick={(e) => { e.stopPropagation(); onToggleWatchlist?.(row.ticker) }}
                      className="rounded-full p-1 hover:bg-white/10"
                    >
                      <Star size={15} className={starred ? 'fill-yellow-300 text-yellow-300' : 'text-slate-500'} />
                    </button>
                  </td>
                  <td className="px-4 py-3 font-bold text-white">
                    <div className="flex items-center gap-2">
                      <TickerLogo ticker={row.ticker} companyName={row.company_name} logoUrl={row.logo_url} size={20} />
                      <span>{row.ticker}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-100">{row.company_name || '—'}</td>
                  <td className="px-4 py-3 text-slate-300">{row.country || 'Unknown'}</td>
                  <td className="px-4 py-3 text-slate-300">{row.sector || 'Unknown'}</td>
                  <td className="px-4 py-3 text-slate-300">{row.current_price != null ? Number(row.current_price).toFixed(2) : '—'}</td>
                  <td className="px-4 py-3 font-semibold text-cyan-300">{Number(row.opportunity_score || 0).toFixed(1)}</td>
                  <td className="px-4 py-3"><span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${signalClassName(signal)}`}>{signal}</span></td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
